from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.db.dependencies import get_current_user, get_db
from app.models.appointment import Appointment
from app.models.barber_availability import BarberAvailability
from app.models.service import Service
from app.models.user import User
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentStatusUpdate,
)


router = APIRouter(
    prefix="/appointments",
    tags=["Appointments"],
)

SA_TIMEZONE = ZoneInfo("Africa/Johannesburg")

ACTIVE_APPOINTMENT_STATUSES = ("pending", "confirmed")


def require_customer(current_user: User) -> None:
    """Ensure the authenticated user is a customer."""

    if current_user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customers can perform this operation.",
        )


def require_barber(current_user: User) -> None:
    """Ensure the authenticated user is the barber."""

    if current_user.role != "barber":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the barber can perform this operation.",
        )


def get_active_barber(db: Session, lock: bool = False) -> User:
    """
    Retrieve the single active barber.

    The application currently supports one barber.
    Optionally lock the barber row to prevent simultaneous bookings.
    """

    statement = select(User).where(
        User.role == "barber",
        User.is_active.is_(True),
    )

    if lock:
        statement = statement.with_for_update()

    barbers = list(db.scalars(statement).all())

    if not barbers:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No active barber is currently available.",
        )

    if len(barbers) > 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Multiple active barber accounts were found. "
                   "The booking service requires exactly one active barber.",
        )

    return barbers[0]


def calculate_end_time(
    start_time: time,
    duration_minutes: int,
) -> time:
    """Calculate the appointment end time without crossing midnight."""

    if start_time.tzinfo is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Appointment times must use local South African time "
                   "without a timezone offset.",
        )

    start_datetime = datetime.combine(date.today(), start_time)
    end_datetime = start_datetime + timedelta(
        minutes=duration_minutes
    )

    if end_datetime.date() != start_datetime.date():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Appointments cannot extend past midnight.",
        )

    return end_datetime.time()


def validate_future_appointment(
    appointment_date: date,
    start_time: time,
) -> None:
    """Reject appointments scheduled in the past."""

    if start_time.tzinfo is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Appointment times must use local South African time "
                   "without a timezone offset.",
        )

    appointment_datetime = datetime.combine(
        appointment_date,
        start_time,
        tzinfo=SA_TIMEZONE,
    )

    current_datetime = datetime.now(SA_TIMEZONE)

    if appointment_datetime <= current_datetime:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Appointments must be booked for a future date and time.",
        )


def check_barber_availability(
    db: Session,
    barber_id: int,
    appointment_date: date,
    start_time: time,
    end_time: time,
) -> None:
    """Ensure the appointment fits inside an available working slot."""

    statement = select(BarberAvailability).where(
        BarberAvailability.barber_id == barber_id,
        BarberAvailability.day_of_week == appointment_date.weekday(),
        BarberAvailability.is_available.is_(True),
        BarberAvailability.start_time <= start_time,
        BarberAvailability.end_time >= end_time,
    )

    availability = db.scalar(statement)

    if availability is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The requested appointment is outside the barber's "
                   "available working hours.",
        )


def check_appointment_conflict(
    db: Session,
    barber_id: int,
    appointment_date: date,
    start_time: time,
    end_time: time,
) -> None:
    """Prevent overlapping pending or confirmed appointments."""

    statement = select(Appointment).where(
        Appointment.barber_id == barber_id,
        Appointment.appointment_date == appointment_date,
        Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
        Appointment.start_time < end_time,
        Appointment.end_time > start_time,
    )

    existing_appointment = db.scalar(statement)

    if existing_appointment is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The requested time conflicts with an existing appointment.",
        )

@router.get(
    "/available-slots",
    summary="Get available appointment times",
)
def get_available_slots(
    service_id: int,
    appointment_date: date,
    db: Session = Depends(get_db),
):
    """
    Return available appointment start and end times
    for a selected service and date.
    """

    # Use South African local time.
    current_datetime = datetime.now(SA_TIMEZONE)

    # Reject dates in the past.
    if appointment_date < current_datetime.date():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Please select today or a future date.",
        )

    # Retrieve the single active barber.
    barber = get_active_barber(db)

    # Retrieve the requested active service.
    service = db.scalar(
        select(Service).where(
            Service.id == service_id,
            Service.is_active.is_(True),
        )
    )

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The requested service does not exist or is inactive.",
        )

    # Retrieve the barber's working hours for the selected weekday.
    availability_records = list(
        db.scalars(
            select(BarberAvailability).where(
                BarberAvailability.barber_id == barber.id,
                BarberAvailability.day_of_week == appointment_date.weekday(),
                BarberAvailability.is_available.is_(True),
            )
        ).all()
    )

    # No working hours means no available appointments.
    if not availability_records:
        return []

    # Retrieve all bookings that occupy the selected date.
    existing_appointments = list(
        db.scalars(
            select(Appointment).where(
                Appointment.barber_id == barber.id,
                Appointment.appointment_date == appointment_date,
                Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
            )
        ).all()
    )

    available_slots = set()

    # Generate possible appointment times.
    for working_hours in availability_records:

        slot_start = datetime.combine(
            appointment_date,
            working_hours.start_time,
        )

        working_end = datetime.combine(
            appointment_date,
            working_hours.end_time,
        )

        while True:

            slot_end = slot_start + timedelta(
                minutes=service.duration_minutes
            )

            # The entire service must fit within working hours.
            if slot_end > working_end:
                break

            start_time = slot_start.time()
            end_time = slot_end.time()

            # Exclude appointments that have already started.
            slot_datetime = datetime.combine(
                appointment_date,
                start_time,
                tzinfo=SA_TIMEZONE,
            )

            if slot_datetime <= current_datetime:
                slot_start += timedelta(minutes=15)
                continue

            # Check whether this slot overlaps an existing booking.
            has_conflict = any(
                appointment.start_time < end_time
                and appointment.end_time > start_time
                for appointment in existing_appointments
            )

            if not has_conflict:
                available_slots.add((start_time, end_time))

            # Move to the next 15-minute interval.
            slot_start += timedelta(minutes=15)

    # Return unique slots in chronological order.
    sorted_slots = sorted(available_slots)

    return [
        {
            "start_time": start_time.isoformat(timespec="minutes"),
            "end_time": end_time.isoformat(timespec="minutes"),
        }
        for start_time, end_time in sorted_slots
    ]

@router.post(
    "/",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_appointment(
    appointment_data: AppointmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allow a customer to book an appointment."""

    require_customer(current_user)

    try:
        # Lock the active barber row to serialize booking operations.
        barber = get_active_barber(db, lock=True)

        # Find the requested active service.
        service = db.scalar(
            select(Service).where(
                Service.id == appointment_data.service_id,
                Service.is_active.is_(True),
            )
        )

        if service is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="The requested service does not exist or is inactive.",
            )

        # Validate the requested date and time.
        validate_future_appointment(
            appointment_data.appointment_date,
            appointment_data.start_time,
        )

        # Calculate the end time using the service's current duration.
        end_time = calculate_end_time(
            appointment_data.start_time,
            service.duration_minutes,
        )

        # Ensure the appointment fits within one availability slot.
        check_barber_availability(
            db=db,
            barber_id=barber.id,
            appointment_date=appointment_data.appointment_date,
            start_time=appointment_data.start_time,
            end_time=end_time,
        )

        # Prevent overlapping bookings.
        check_appointment_conflict(
            db=db,
            barber_id=barber.id,
            appointment_date=appointment_data.appointment_date,
            start_time=appointment_data.start_time,
            end_time=end_time,
        )

        appointment = Appointment(
            customer_id=current_user.id,
            barber_id=barber.id,
            service_id=service.id,
            service_name=service.name,
            duration_minutes=service.duration_minutes,
            appointment_date=appointment_data.appointment_date,
            start_time=appointment_data.start_time,
            end_time=end_time,
            agreed_price=service.price,
            status="pending",
            service_address=appointment_data.service_address,
            notes=appointment_data.notes,
        )

        db.add(appointment)
        db.commit()
        db.refresh(appointment)

        return appointment

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The appointment could not be created because of a "
                   "database constraint conflict.",
        )


@router.get(
    "/me",
    response_model=list[AppointmentResponse],
)
def get_my_appointments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve appointments belonging to the authenticated customer."""

    require_customer(current_user)

    statement = (
        select(Appointment)
        .where(Appointment.customer_id == current_user.id)
        .order_by(
            Appointment.appointment_date.desc(),
            Appointment.start_time.desc(),
        )
    )

    return list(db.scalars(statement).all())


@router.get(
    "/",
    response_model=list[AppointmentResponse],
)
def get_all_appointments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allow the barber to retrieve all appointments."""

    require_barber(current_user)

    statement = (
        select(Appointment)
        .options(selectinload(Appointment.customer))
        .where(Appointment.barber_id == current_user.id)
        .order_by(
            Appointment.appointment_date,
            Appointment.start_time,
        )
    )

    return list(db.scalars(statement).all())


@router.get(
    "/{appointment_id}",
    response_model=AppointmentResponse,
)
def get_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve one appointment with role-based access control."""

    appointment = db.get(Appointment, appointment_id)

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    if current_user.role == "customer":
        if appointment.customer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not allowed to access this appointment.",
            )

    elif current_user.role == "barber":
        if appointment.barber_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not allowed to access this appointment.",
            )

    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to access appointments.",
        )

    return appointment


@router.patch(
    "/{appointment_id}/status",
    response_model=AppointmentResponse,
)
def update_appointment_status(
    appointment_id: int,
    status_data: AppointmentStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allow the barber to confirm, complete or cancel appointments."""

    require_barber(current_user)

    appointment = db.scalar(
        select(Appointment)
        .where(
            Appointment.id == appointment_id,
            Appointment.barber_id == current_user.id,
        )
        .with_for_update()
    )

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    allowed_transitions = {
        "pending": {"confirmed", "cancelled"},
        "confirmed": {"completed", "cancelled"},
        "completed": set(),
        "cancelled": set(),
    }

    new_status = status_data.status

    if new_status not in allowed_transitions[appointment.status]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot change appointment status from "
                   f"'{appointment.status}' to '{new_status}'.",
        )

    appointment.status = new_status

    db.commit()
    db.refresh(appointment)

    return appointment


@router.patch(
    "/{appointment_id}/cancel",
    response_model=AppointmentResponse,
)
def cancel_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allow customers to cancel their own pending or confirmed bookings."""

    require_customer(current_user)

    appointment = db.scalar(
        select(Appointment)
        .where(
            Appointment.id == appointment_id,
            Appointment.customer_id == current_user.id,
        )
        .with_for_update()
    )

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    if appointment.status not in ("pending", "confirmed"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending or confirmed appointments can be cancelled.",
        )

    appointment.status = "cancelled"

    db.commit()
    db.refresh(appointment)

    return appointment

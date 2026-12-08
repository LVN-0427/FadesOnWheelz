from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.dependencies import get_current_user, get_db
from app.models.barber_availability import BarberAvailability
from app.models.user import User
from app.schemas import (
    BarberAvailabilityCreate,
    BarberAvailabilityResponse,
    BarberAvailabilityUpdate,
)


router = APIRouter(
    prefix="/barber-availability",
    tags=["Barber Availability"],
)


def require_barber(current_user: User) -> None:
    """Ensure that only the barber can manage availability."""

    if current_user.role != "barber":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the barber can manage availability.",
        )


@router.get(
    "/",
    response_model=list[BarberAvailabilityResponse],
)
def list_public_availability(
    db: Session = Depends(get_db),
) -> list[BarberAvailability]:
    """
    Return all available working-time slots.

    This endpoint is publicly accessible.
    """

    availability = db.scalars(
        select(BarberAvailability)
        .where(BarberAvailability.is_available.is_(True))
        .order_by(
            BarberAvailability.day_of_week,
            BarberAvailability.start_time,
        )
    ).all()

    return list(availability)


@router.get(
    "/manage",
    response_model=list[BarberAvailabilityResponse],
)
def list_barber_availability(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[BarberAvailability]:
    """
    Return all availability records belonging to the authenticated barber,
    including unavailable slots.
    """

    require_barber(current_user)

    availability = db.scalars(
        select(BarberAvailability)
        .where(
            BarberAvailability.barber_id == current_user.id
        )
        .order_by(
            BarberAvailability.day_of_week,
            BarberAvailability.start_time,
        )
    ).all()

    return list(availability)


@router.post(
    "/",
    response_model=BarberAvailabilityResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_availability(
    availability_data: BarberAvailabilityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BarberAvailability:
    """Create a new working-time slot for the authenticated barber."""

    require_barber(current_user)

    new_availability = BarberAvailability(
        barber_id=current_user.id,
        day_of_week=availability_data.day_of_week,
        start_time=availability_data.start_time,
        end_time=availability_data.end_time,
        is_available=availability_data.is_available,
    )

    db.add(new_availability)
    db.commit()
    db.refresh(new_availability)

    return new_availability


@router.patch(
    "/{availability_id}",
    response_model=BarberAvailabilityResponse,
)
def update_availability(
    availability_id: int,
    availability_data: BarberAvailabilityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BarberAvailability:
    """Partially update one of the barber's availability records."""

    require_barber(current_user)

    availability = db.scalar(
        select(BarberAvailability).where(
            BarberAvailability.id == availability_id,
            BarberAvailability.barber_id == current_user.id,
        )
    )

    if availability is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Availability record not found.",
        )

    update_data = availability_data.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided for an update.",
        )

    # Determine the complete time range after applying the update.
    new_start_time = update_data.get(
        "start_time",
        availability.start_time,
    )

    new_end_time = update_data.get(
        "end_time",
        availability.end_time,
    )

    # Validate the combined time range, including existing values.
    if new_start_time >= new_end_time:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Start time must be earlier than end time.",
        )

    for field, value in update_data.items():
        setattr(availability, field, value)

    db.commit()
    db.refresh(availability)

    return availability


@router.delete(
    "/{availability_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_availability(
    availability_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete one of the authenticated barber's availability records."""

    require_barber(current_user)

    availability = db.scalar(
        select(BarberAvailability).where(
            BarberAvailability.id == availability_id,
            BarberAvailability.barber_id == current_user.id,
        )
    )

    if availability is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Availability record not found.",
        )

    db.delete(availability)
    db.commit()

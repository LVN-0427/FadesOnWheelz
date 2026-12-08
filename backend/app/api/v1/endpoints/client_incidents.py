from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.dependencies import get_current_user, get_db
from app.models.appointment import Appointment
from app.models.client_incident import ClientIncident
from app.models.user import User
from app.schemas import (
    ClientIncidentCreate,
    ClientIncidentResponse,
    ClientIncidentUpdate,
)


router = APIRouter(
    prefix="/client-incidents",
    tags=["Client Incidents"],
)


def require_barber(current_user: User) -> None:
    """Restrict incident management to authenticated barbers."""

    if current_user.role != "barber":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the barber can manage client incidents.",
        )


def get_customer(
    customer_id: int,
    db: Session,
) -> User:
    """Retrieve an existing customer account."""

    customer = db.scalar(
        select(User).where(
            User.id == customer_id,
            User.role == "customer",
        )
    )

    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found.",
        )

    return customer


def validate_appointment(
    appointment_id: int,
    customer_id: int,
    barber_id: int,
    db: Session,
) -> Appointment:
    """Ensure an appointment belongs to this customer and barber."""

    appointment = db.scalar(
        select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.customer_id == customer_id,
            Appointment.barber_id == barber_id,
        )
    )

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found for this customer.",
        )

    return appointment


def get_barber_incident(
    incident_id: int,
    barber_id: int,
    db: Session,
) -> ClientIncident:
    """Retrieve an incident recorded by the authenticated barber."""

    incident = db.scalar(
        select(ClientIncident).where(
            ClientIncident.id == incident_id,
            ClientIncident.recorded_by == barber_id,
        )
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client incident not found.",
        )

    return incident


# --------------------------------------------------
# Create an incident
# --------------------------------------------------

@router.post(
    "/",
    response_model=ClientIncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_client_incident(
    incident_data: ClientIncidentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_barber(current_user)

    get_customer(
        customer_id=incident_data.customer_id,
        db=db,
    )

    if incident_data.appointment_id is not None:
        validate_appointment(
            appointment_id=incident_data.appointment_id,
            customer_id=incident_data.customer_id,
            barber_id=current_user.id,
            db=db,
        )

    incident = ClientIncident(
        customer_id=incident_data.customer_id,
        recorded_by=current_user.id,
        appointment_id=incident_data.appointment_id,
        incident_type=incident_data.incident_type,
        description=incident_data.description,
        incident_date=incident_data.incident_date,
    )

    db.add(incident)

    try:
        db.commit()
        db.refresh(incident)

    except Exception:
        db.rollback()
        raise

    return incident


# --------------------------------------------------
# List incidents recorded by the barber
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[ClientIncidentResponse],
)
def list_client_incidents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_barber(current_user)

    incidents = db.scalars(
        select(ClientIncident)
        .where(
            ClientIncident.recorded_by == current_user.id,
        )
        .order_by(
            ClientIncident.incident_date.desc(),
            ClientIncident.id.desc(),
        )
    ).all()

    return incidents


# --------------------------------------------------
# Retrieve an individual incident
# --------------------------------------------------

@router.get(
    "/{incident_id}",
    response_model=ClientIncidentResponse,
)
def get_client_incident(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_barber(current_user)

    return get_barber_incident(
        incident_id=incident_id,
        barber_id=current_user.id,
        db=db,
    )


# --------------------------------------------------
# Update an incident
# --------------------------------------------------

@router.patch(
    "/{incident_id}",
    response_model=ClientIncidentResponse,
)
def update_client_incident(
    incident_id: int,
    incident_data: ClientIncidentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_barber(current_user)

    incident = get_barber_incident(
        incident_id=incident_id,
        barber_id=current_user.id,
        db=db,
    )

    update_data = incident_data.model_dump(
        exclude_unset=True,
    )

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided.",
        )

    if "appointment_id" in update_data:
        appointment_id = update_data["appointment_id"]

        if appointment_id is not None:
            validate_appointment(
                appointment_id=appointment_id,
                customer_id=incident.customer_id,
                barber_id=current_user.id,
                db=db,
            )

    for field, value in update_data.items():
        setattr(incident, field, value)

    try:
        db.commit()
        db.refresh(incident)

    except Exception:
        db.rollback()
        raise

    return incident


# --------------------------------------------------
# Delete an incident
# --------------------------------------------------

@router.delete(
    "/{incident_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_client_incident(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_barber(current_user)

    incident = get_barber_incident(
        incident_id=incident_id,
        barber_id=current_user.id,
        db=db,
    )

    db.delete(incident)
    db.commit()

    return None

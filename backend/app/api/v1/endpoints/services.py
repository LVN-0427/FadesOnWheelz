from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.dependencies import get_current_user, get_db
from app.models.service import Service
from app.models.user import User
from app.schemas import (
    ServiceCreate,
    ServiceResponse,
    ServiceUpdate,
)


router = APIRouter(
    prefix="/services",
    tags=["Services"],
)


def require_barber(current_user: User) -> None:
    """
    Ensure that only the barber can manage services.
    """

    if current_user.role != "barber":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the barber can manage services.",
        )


@router.get(
    "/",
    response_model=list[ServiceResponse],
)
def list_services(
    db: Session = Depends(get_db),
) -> list[Service]:
    """
    Retrieve all active services.
    """

    services = db.scalars(
        select(Service)
        .where(Service.is_active.is_(True))
        .order_by(Service.name)
    ).all()

    return list(services)


@router.get(
    "/{service_id}",
    response_model=ServiceResponse,
)
def get_service(
    service_id: int,
    db: Session = Depends(get_db),
) -> Service:
    """
    Retrieve an individual active service.
    """

    service = db.scalar(
        select(Service).where(
            Service.id == service_id,
            Service.is_active.is_(True),
        )
    )

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found.",
        )

    return service


@router.post(
    "/",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_service(
    service_data: ServiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Service:
    """
    Create a new service.

    Only the barber can create services.
    """

    require_barber(current_user)

    new_service = Service(
        name=service_data.name,
        description=service_data.description,
        duration_minutes=service_data.duration_minutes,
        price=service_data.price,
        is_active=True,
    )

    db.add(new_service)

    try:
        db.commit()
        db.refresh(new_service)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A service with this name already exists.",
        )

    return new_service


@router.patch(
    "/{service_id}",
    response_model=ServiceResponse,
)
def update_service(
    service_id: int,
    service_data: ServiceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Service:
    """
    Partially update an existing service.

    Only the barber can update services.
    """

    require_barber(current_user)

    service = db.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found.",
        )

    update_data = service_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided for an update.",
        )

    # Service activation and deactivation must use the dedicated endpoint.
    if "is_active" in update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use the dedicated endpoint to deactivate a service.",
        )

    for field, value in update_data.items():
        setattr(service, field, value)

    try:
        db.commit()
        db.refresh(service)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update service. Check for duplicate service names.",
        )

    return service


@router.patch(
    "/{service_id}/deactivate",
    response_model=ServiceResponse,
)
def deactivate_service(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Service:
    """
    Deactivate a service without deleting its database record.
    """

    require_barber(current_user)

    service = db.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found.",
        )

    if not service.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Service is already inactive.",
        )

    service.is_active = False

    db.commit()
    db.refresh(service)

    return service
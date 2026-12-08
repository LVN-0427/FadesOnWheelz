from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.dependencies import get_current_user, get_db
from app.models.customer_profile import CustomerProfile
from app.models.user import User
from app.schemas import (
    CustomerProfileCreate,
    CustomerProfileResponse,
    CustomerProfileUpdate,
)


router = APIRouter(
    prefix="/customer-profiles",
    tags=["Customer Profiles"],
)


def require_customer(current_user: User) -> None:
    """
    Ensure that only customer accounts can manage customer profiles.
    """

    if current_user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customer accounts can manage customer profiles.",
        )


@router.post(
    "/",
    response_model=CustomerProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_customer_profile(
    profile_data: CustomerProfileCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CustomerProfile:
    """
    Create a profile for the currently authenticated customer.
    """

    require_customer(current_user)

    existing_profile = db.scalar(
        select(CustomerProfile).where(
            CustomerProfile.user_id == current_user.id
        )
    )

    if existing_profile is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer profile already exists for this account.",
        )

    new_profile = CustomerProfile(
        user_id=current_user.id,
        phone_number=profile_data.phone_number,
        address=profile_data.address,
    )

    db.add(new_profile)

    try:
        db.commit()
        db.refresh(new_profile)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer profile already exists for this account.",
        )

    return new_profile


@router.get(
    "/me",
    response_model=CustomerProfileResponse,
)
def get_customer_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CustomerProfile:
    """
    Retrieve the currently authenticated customer's profile.
    """

    require_customer(current_user)

    profile = db.scalar(
        select(CustomerProfile).where(
            CustomerProfile.user_id == current_user.id
        )
    )

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer profile not found.",
        )

    return profile


@router.patch(
    "/me",
    response_model=CustomerProfileResponse,
)
def update_customer_profile(
    profile_data: CustomerProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CustomerProfile:
    """
    Partially update the authenticated customer's profile.
    """

    require_customer(current_user)

    profile = db.scalar(
        select(CustomerProfile).where(
            CustomerProfile.user_id == current_user.id
        )
    )

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer profile not found.",
        )

    update_data = profile_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided for an update.",
        )

    for field, value in update_data.items():
        setattr(profile, field, value)

    try:
        db.commit()
        db.refresh(profile)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to update customer profile.",
        )

    return profile
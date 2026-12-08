
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.dependencies import get_current_user, get_db
from app.models.appointment import Appointment
from app.models.travel_expense import TravelExpense
from app.models.user import User
from app.schemas import (
    TravelExpenseCreate,
    TravelExpenseResponse,
    TravelExpenseUpdate,
)


router = APIRouter(
    prefix="/travel-expenses",
    tags=["Travel Expenses"],
)


def require_barber(current_user: User) -> None:
    """
    Ensure that only the barber can manage travel expenses.
    """

    if current_user.role != "barber":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the barber can manage travel expenses.",
        )


def get_barber_appointment(
    appointment_id: int,
    barber_id: int,
    db: Session,
) -> Appointment:
    """
    Retrieve an appointment belonging to the authenticated barber.
    """

    appointment = db.scalar(
        select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.barber_id == barber_id,
        )
    )

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    return appointment


def get_barber_expense(
    expense_id: int,
    barber_id: int,
    db: Session,
) -> TravelExpense:
    """
    Retrieve an expense only if its appointment belongs to the barber.
    """

    expense = db.scalar(
        select(TravelExpense)
        .join(
            Appointment,
            TravelExpense.appointment_id == Appointment.id,
        )
        .where(
            TravelExpense.id == expense_id,
            Appointment.barber_id == barber_id,
        )
    )

    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Travel expense not found.",
        )

    return expense


@router.post(
    "/",
    response_model=TravelExpenseResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_travel_expense(
    expense_data: TravelExpenseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TravelExpense:
    """
    Record a travel expense against the barber's appointment.
    """

    require_barber(current_user)

    get_barber_appointment(
        appointment_id=expense_data.appointment_id,
        barber_id=current_user.id,
        db=db,
    )

    new_expense = TravelExpense(
        appointment_id=expense_data.appointment_id,
        expense_type=expense_data.expense_type,
        amount=expense_data.amount,
        distance_km=expense_data.distance_km,
        description=expense_data.description,
        expense_date=expense_data.expense_date,
    )

    db.add(new_expense)

    try:
        db.commit()
        db.refresh(new_expense)

    except Exception:
        db.rollback()
        raise

    return new_expense


@router.get(
    "/",
    response_model=list[TravelExpenseResponse],
)
def list_travel_expenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[TravelExpense]:
    """
    Retrieve all travel expenses associated with the barber's appointments.
    """

    require_barber(current_user)

    expenses = db.scalars(
        select(TravelExpense)
        .join(
            Appointment,
            TravelExpense.appointment_id == Appointment.id,
        )
        .where(
            Appointment.barber_id == current_user.id,
        )
        .order_by(
            TravelExpense.expense_date.desc(),
            TravelExpense.id.desc(),
        )
    ).all()

    return list(expenses)


@router.get(
    "/{expense_id}",
    response_model=TravelExpenseResponse,
)
def get_travel_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TravelExpense:
    """
    Retrieve an individual travel expense.
    """

    require_barber(current_user)

    return get_barber_expense(
        expense_id=expense_id,
        barber_id=current_user.id,
        db=db,
    )


@router.patch(
    "/{expense_id}",
    response_model=TravelExpenseResponse,
)
def update_travel_expense(
    expense_id: int,
    expense_data: TravelExpenseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TravelExpense:
    """
    Partially update an existing travel expense.
    """

    require_barber(current_user)

    expense = get_barber_expense(
        expense_id=expense_id,
        barber_id=current_user.id,
        db=db,
    )

    update_data = expense_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided for an update.",
        )

    for field, value in update_data.items():
        setattr(expense, field, value)

    db.commit()
    db.refresh(expense)

    return expense


@router.delete(
    "/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_travel_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete an existing travel expense.
    """

    require_barber(current_user)

    expense = get_barber_expense(
        expense_id=expense_id,
        barber_id=current_user.id,
        db=db,
    )

    db.delete(expense)
    db.commit()

    return None

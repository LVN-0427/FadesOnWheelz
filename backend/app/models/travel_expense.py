from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class TravelExpense(Base):
    """
    Records travel-related expenses associated
    with a customer appointment.
    """

    __tablename__ = "travel_expenses"

    __table_args__ = (
        CheckConstraint(
            "expense_type IN ('fuel', 'parking', 'toll', 'other')",
            name="check_travel_expense_type",
        ),
        CheckConstraint(
            "amount > 0",
            name="check_travel_expense_amount",
        ),
        CheckConstraint(
            "distance_km IS NULL OR distance_km >= 0",
            name="check_travel_expense_distance",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    # Associated appointment
    appointment_id: Mapped[int] = mapped_column(
        ForeignKey("appointments.id"),
        nullable=False,
        index=True,
    )

    # Expense classification
    expense_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    # Expense amount in ZAR
    amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    # Distance travelled in kilometres
    distance_km: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )

    # Additional information
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Date the expense occurred
    expense_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    # Creation timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Appointment relationship
    appointment: Mapped["Appointment"] = relationship(
        "Appointment",
        back_populates="travel_expenses",
    )
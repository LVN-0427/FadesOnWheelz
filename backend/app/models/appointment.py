from datetime import date, datetime, time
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
    Time,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.travel_expense import TravelExpense


class Appointment(Base):
    """
    Represents a customer booking with the barber.

    Each appointment records the service and agreed
    price at the time the booking is created.
    """

    __tablename__ = "appointments"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'confirmed', 'completed', 'cancelled')",
            name="check_appointment_status",
        ),
        CheckConstraint(
            "agreed_price >= 0",
            name="check_appointment_agreed_price",
        ),
        CheckConstraint(
            "duration_minutes > 0",
            name="check_appointment_duration",
        ),
        CheckConstraint(
            "end_time > start_time",
            name="check_appointment_time_range",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    # Customer and barber accounts
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    barber_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # Selected service from the barber's catalogue
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id"),
        nullable=False,
        index=True,
    )

    # Service details captured when booking
    service_name: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    duration_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # Appointment date and time
    appointment_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )

    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )

    # Agreed price captured at booking time
    agreed_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    # Booking status
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default=text("'pending'"),
        nullable=False,
    )

    # Customer's service location
    service_address: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    # Optional booking instructions
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Database relationships
    customer: Mapped["User"] = relationship(
        "User",
        foreign_keys=[customer_id],
    )

    barber: Mapped["User"] = relationship(
        "User",
        foreign_keys=[barber_id],
    )

    service: Mapped["Service"] = relationship(
        "Service",
    )

    travel_expenses: Mapped[list["TravelExpense"]] = relationship(
        "TravelExpense",
        back_populates="appointment",
    )
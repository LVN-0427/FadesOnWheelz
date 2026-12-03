from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ClientIncident(Base):
    """
    Stores factual incidents involving customers.

    Incident records are intended for barber-only access.
    """

    __tablename__ = "client_incidents"

    __table_args__ = (
        CheckConstraint(
            "incident_type IN "
            "('missed_appointment', 'late_cancellation', "
            "'address_issue', 'dispute', 'misconduct', 'other')",
            name="check_client_incident_type",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    # Customer involved in the incident
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # Barber who recorded the incident
    recorded_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # Optional appointment reference
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"),
        nullable=True,
        index=True,
    )

    # Incident classification
    incident_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    # Factual incident description
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Date the incident occurred
    incident_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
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

    # Relationships
    customer: Mapped["User"] = relationship(
        "User",
        foreign_keys=[customer_id],
    )

    barber: Mapped["User"] = relationship(
        "User",
        foreign_keys=[recorded_by],
    )

    appointment: Mapped["Appointment | None"] = relationship(
        "Appointment",
    )

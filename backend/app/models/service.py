from datetime import datetime
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from decimal import Decimal


class Service(Base):
    """
    Represents a service offered by the barber.

    The barber manages the available services.
    Customers can only book active services.
    """

    __tablename__ = "services"

    __table_args__ = (
        CheckConstraint(
            "price >= 0",
            name="check_service_price",
        ),
        CheckConstraint(
            "duration_minutes > 0",
            name="check_service_duration",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    # Service information
    name: Mapped[str] = mapped_column(
        String(120),
        unique=True,
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Service duration in minutes
    duration_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # Service price in South African Rand
    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    # Service availability
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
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

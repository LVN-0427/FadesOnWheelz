from datetime import time
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    SmallInteger,
    Time,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class BarberAvailability(Base):
    """
    Defines the barber's weekly working schedule.
    """

    __tablename__ = "barber_availability"

    __table_args__ = (
        CheckConstraint(
            "day_of_week BETWEEN 0 AND 6",
            name="check_availability_day_of_week",
        ),
        CheckConstraint(
            "start_time < end_time",
            name="check_availability_time_range",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    # Barber account
    barber_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # 0 = Monday, 6 = Sunday
    day_of_week: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
    )

    # Working hours
    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )

    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )

    # Availability status
    is_available: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )
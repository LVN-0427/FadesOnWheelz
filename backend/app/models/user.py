from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class User(Base):
    """
    Represents an account in FadesOnWheelz.

    A user can have either the barber or customer role.
    """

    __tablename__ = "users"

    # Ensure only supported account roles are stored.
    __table_args__ = (
        CheckConstraint(
            "role IN ('barber', 'customer')",
            name="check_user_role",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    # Relationship with CustomerProfile
    customer_profile: Mapped["CustomerProfile | None"] = relationship(
    back_populates="user",
    uselist=False,
    cascade="all, delete-orphan",
    )

    # Personal information
    full_name: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    # Authentication
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # Account role
    role: Mapped[str] = mapped_column(
        String(20),
        default="customer",
        nullable=False,
    )

    # Account status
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

    def __repr__(self) -> str:
        return (
            f"User(id={self.id}, "
            f"email='{self.email}', "
            f"role='{self.role}')"
        )
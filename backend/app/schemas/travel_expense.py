from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


ExpenseType = Literal[
    "fuel",
    "parking",
    "toll",
    "other",
]


class TravelExpenseCreate(BaseModel):
    """Schema for recording a travel expense."""

    appointment_id: int = Field(gt=0)

    expense_type: ExpenseType

    amount: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2,
    )

    distance_km: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )

    description: str | None = Field(
        default=None,
        max_length=2000,
    )

    expense_date: date

    @field_validator("description")
    @classmethod
    def validate_description(
        cls,
        value: str | None,
    ) -> str | None:

        if value is not None:
            value = value.strip()

            if not value:
                return None

        return value


class TravelExpenseUpdate(BaseModel):
    """Schema for partially updating a travel expense."""

    expense_type: ExpenseType | None = None

    amount: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=10,
        decimal_places=2,
    )

    distance_km: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )

    description: str | None = Field(
        default=None,
        max_length=2000,
    )

    expense_date: date | None = None

    @field_validator("description")
    @classmethod
    def validate_description(
        cls,
        value: str | None,
    ) -> str | None:

        if value is not None:
            value = value.strip()

            if not value:
                return None

        return value

    @model_validator(mode="after")
    def validate_required_fields(self):
        required_fields = (
            "expense_type",
            "amount",
            "expense_date",
        )

        for field in required_fields:
            if field in self.model_fields_set:
                if getattr(self, field) is None:
                    raise ValueError(
                        f"{field} cannot be null."
                    )

        return self


class TravelExpenseResponse(BaseModel):
    """Schema for returning travel expense information."""

    id: int

    appointment_id: int

    expense_type: ExpenseType

    amount: Decimal

    distance_km: Decimal | None

    description: str | None

    expense_date: date

    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal
from pydantic import AliasPath, model_validator

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


AppointmentStatus = Literal[
    "pending",
    "confirmed",
    "completed",
    "cancelled",
]


class AppointmentCreate(BaseModel):
    """Schema for submitting a new appointment booking."""

    service_id: int = Field(gt=0)

    appointment_date: date

    start_time: time

    service_address: str = Field(
        min_length=5,
        max_length=500,
    )

    notes: str | None = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("service_address")
    @classmethod
    def validate_service_address(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Service address cannot be empty.")

        return value

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()

            if not value:
                return None

        return value

class AppointmentStatusUpdate(BaseModel):
    """Schema for barber-controlled appointment status changes."""

    status: Literal[
        "confirmed",
        "completed",
        "cancelled",
    ]

class AppointmentUpdate(BaseModel):
    """Schema for partially updating an appointment."""

    appointment_date: date | None = None
    start_time: time | None = None

    service_address: str | None = Field(
        default=None,
        min_length=5,
        max_length=500,
    )

    notes: str | None = Field(
        default=None,
        max_length=2000,
    )

    status: AppointmentStatus | None = None

    @field_validator("service_address")
    @classmethod
    def validate_service_address(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError("Service address cannot be empty.")

        return value

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()

            if not value:
                return None

        return value

    @model_validator(mode="after")
    def validate_required_fields(self):
        if "appointment_date" in self.model_fields_set:
            if self.appointment_date is None:
                raise ValueError("Appointment date cannot be null.")

        if "start_time" in self.model_fields_set:
            if self.start_time is None:
                raise ValueError("Start time cannot be null.")

        if "service_address" in self.model_fields_set:
            if self.service_address is None:
                raise ValueError("Service address cannot be null.")

        if "status" in self.model_fields_set:
            if self.status is None:
                raise ValueError("Appointment status cannot be null.")

        return self



class AppointmentResponse(BaseModel):
    """Schema for returning appointment information."""

    id: int

    customer_id: int
    customer_name: str

    barber_id: int
    service_id: int

    service_name: str
    duration_minutes: int

    appointment_date: date
    start_time: time
    end_time: time

    agreed_price: Decimal

    status: AppointmentStatus

    service_address: str
    notes: str | None

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )

    customer_name: str = Field(
        validation_alias=AliasPath("customer", "full_name")
    )

from datetime import date, datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


IncidentType = Literal[
    "missed_appointment",
    "late_cancellation",
    "address_issue",
    "dispute",
    "misconduct",
    "other",
]


class ClientIncidentCreate(BaseModel):
    """Schema for recording a customer incident."""

    customer_id: int = Field(gt=0)

    appointment_id: int | None = Field(
        default=None,
        gt=0,
    )

    incident_type: IncidentType

    description: str = Field(
        min_length=10,
        max_length=5000,
    )

    incident_date: date

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Incident description cannot be empty."
            )

        return value 


class ClientIncidentUpdate(BaseModel):
    """Schema for partially updating a customer incident."""

    appointment_id: int | None = Field(
        default=None,
        gt=0,
    )

    incident_type: IncidentType | None = None

    description: str | None = Field(
        default=None,
        min_length=10,
        max_length=5000,
    )

    incident_date: date | None = None

    @field_validator("description")
    @classmethod
    def validate_description(
        cls,
        value: str | None,
    ) -> str | None:

        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError(
                    "Incident description cannot be empty."
                )

        return value

    @model_validator(mode="after")
    def validate_required_fields(self):
        required_fields = (
            "incident_type",
            "description",
            "incident_date",
        )

        for field in required_fields:
            if field in self.model_fields_set:
                if getattr(self, field) is None:
                    raise ValueError(f"{field} cannot be null.")

        return self


class ClientIncidentResponse(BaseModel):
    """Schema for returning customer incident information."""

    id: int

    customer_id: int
    recorded_by: int
    appointment_id: int | None

    incident_type: IncidentType

    description: str

    incident_date: date

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
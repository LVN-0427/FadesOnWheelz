from datetime import time

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class BarberAvailabilityCreate(BaseModel):
    """
    Schema for creating a barber availability schedule.

    barber_id is assigned by the backend using the
    authenticated barber's account.
    """

    day_of_week: int = Field(
        ge=0,
        le=6,
        description="Monday = 0, Sunday = 6",
    )

    start_time: time
    end_time: time
    is_available: bool = True

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.start_time >= self.end_time:
            raise ValueError(
                "Start time must be earlier than end time."
            )

        return self


class BarberAvailabilityUpdate(BaseModel):
    """
    Schema for partially updating an availability record.
    """

    day_of_week: int | None = Field(
        default=None,
        ge=0,
        le=6,
    )

    start_time: time | None = None
    end_time: time | None = None
    is_available: bool | None = None

    @field_validator(
        "day_of_week",
        "start_time",
        "end_time",
        "is_available",
        mode="before",
    )
    @classmethod
    def reject_null_values(cls, value):
        if value is None:
            raise ValueError(
                "This field cannot be null."
            )

        return value

    @model_validator(mode="after")
    def validate_time_range(self):
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.start_time >= self.end_time
        ):
            raise ValueError(
                "Start time must be earlier than end time."
            )

        return self


class BarberAvailabilityResponse(BaseModel):
    """
    Schema returned when the API provides availability information.
    """

    id: int
    barber_id: int
    day_of_week: int
    start_time: time
    end_time: time
    is_available: bool

    model_config = ConfigDict(from_attributes=True)

from pydantic import BaseModel, ConfigDict, Field, field_validator

class CustomerProfileCreate(BaseModel):
    """
    Schema for creating a customer profile.

    user_id is deliberately excluded because the
    authenticated user's ID should be assigned by
    the application, not supplied by the customer.
    """

    phone_number: str | None = Field(
        default=None,
        max_length=20
    )

    address: str | None = Field(
        default=None,
        max_length=500
    )

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError("Phone number cannot be empty.")

        allowed_characters = set("+0123456789 ()-")

        if not all(char in allowed_characters for char in value):
            raise ValueError("Phone number contains invalid characters.")

        if value.count("+") > 1 or ("+" in value and not value.startswith("+")):
            raise ValueError("The + symbol must appear only at the beginning.")

        digit_count = sum(char.isdigit() for char in value)

        if not 7 <= digit_count <= 15:
            raise ValueError("Phone number must contain between 7 and 15 digits.")

        return value

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError("Address cannot be empty.")

        return value


class CustomerProfileUpdate(BaseModel):
    """
    Schema for updating an existing customer profile.
    Only phone number and address can be updated.
    """

    phone_number: str | None = Field(
        default=None,
        max_length=20
    )

    address: str | None = Field(
        default=None,
        max_length=500
    )

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError("Phone number cannot be empty.")

        allowed_characters = set("+0123456789 ()-")

        if not all(char in allowed_characters for char in value):
            raise ValueError("Phone number contains invalid characters.")

        if value.count("+") > 1 or ("+" in value and not value.startswith("+")):
            raise ValueError("The + symbol must appear only at the beginning.")

        digit_count = sum(char.isdigit() for char in value)

        if not 7 <= digit_count <= 15:
            raise ValueError("Phone number must contain between 7 and 15 digits.")

        return value

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError("Address cannot be empty.")

        return value


class CustomerProfileResponse(BaseModel):
    """
    Schema returned when the API provides customer profile information.
    """

    id: int
    user_id: int
    phone_number: str | None
    address: str | None

    model_config = ConfigDict(from_attributes=True)

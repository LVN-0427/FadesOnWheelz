from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """
    Schema for registering a new customer account.

    Public registration does not allow users to choose
    their own role or account status.
    """

    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(BaseModel):
    """
    Schema for updating basic user information.

    Role, password and account status are deliberately
    excluded from this general update schema.
    """

    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150
    )

    email: EmailStr | None = None


class UserResponse(BaseModel):
    """
    Schema returned when the API provides user information.

    The hashed password is never exposed in API responses.
    """

    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """
    Schema for customer and barber login.

    Authentication is performed using email and password.
    """

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """
    Schema returned after successful authentication.

    Contains the JWT access token and its token type.
    """

    access_token: str
    token_type: Literal["bearer"] = "bearer"
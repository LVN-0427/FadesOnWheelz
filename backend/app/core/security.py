from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from pwdlib import PasswordHash

from app.core.config import settings


# Initialize the recommended Argon2 password hashing configuration.
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Hash a plain-text password using Argon2.

    Returns:
        The securely hashed password.
    """
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """
    Verify a plain-text password against its stored hash.

    Returns:
        True if the password matches, otherwise False.
    """
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(
    subject: str | int,
    expires_delta: timedelta | None = None
) -> str:
    """
    Create a signed JWT access token.

    The subject identifies the authenticated user.
    The token includes issued-at and expiration timestamps.
    """
    if not str(subject).strip():
        raise ValueError("Token subject cannot be empty.")

    now = datetime.now(timezone.utc)

    if expires_delta is None:
        expires_delta = timedelta(
            minutes=settings.access_token_expire_minutes
        )

    payload = {
        "sub": str(subject),
        "iat": now,
        "exp": now + expires_delta,
    }

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm
    )


def decode_access_token(token: str) -> dict[str, Any] | None:
    """
    Decode and validate a JWT access token.

    Returns:
        The decoded token payload if valid.
        None if the token is invalid, expired or malformed.
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )

        # Ensure the token contains a valid user identifier.
        subject = payload.get("sub")

        if not isinstance(subject, str) or not subject.strip():
            return None

        return payload

    except JWTError:
        return None
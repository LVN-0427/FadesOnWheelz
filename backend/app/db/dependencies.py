from collections.abc import Generator

from sqlalchemy.orm import Session

from app.db.session import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """
    Provides a database session to FastAPI endpoints.

    A new session is created for each request.
    The session is closed when the request finishes.
    """

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()

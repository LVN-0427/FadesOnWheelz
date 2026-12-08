from getpass import getpass

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import User


def main():
    print("\n=== FadesOnWheelz Demo Barber Account Setup ===")
    print("Use this script only with your demo database.\n")

    full_name = input("Demo barber full name: ").strip()
    email = input("Demo barber email: ").strip().lower()

    if not full_name or len(full_name) > 120:
        raise SystemExit("Invalid full name.")

    if not email or len(email) > 255 or "@" not in email:
        raise SystemExit("Please enter a valid email address.")

    password = getpass("Create demo password (12-128 characters): ")
    confirm_password = getpass("Confirm demo password: ")

    if len(password) < 12 or len(password) > 128:
        raise SystemExit("Password must be between 12 and 128 characters.")

    if password != confirm_password:
        raise SystemExit("Passwords do not match.")

    db = SessionLocal()

    try:
        existing_user = db.scalar(
            select(User).where(func.lower(User.email) == email)
        )

        if existing_user:
            raise SystemExit(
                "An account with this email already exists. "
                "No changes were made."
            )

        active_barber = db.scalar(
            select(User).where(
                User.role == "barber",
                User.is_active.is_(True),
            )
        )

        if active_barber:
            raise SystemExit(
                "An active barber account already exists. "
                "No second barber account was created."
            )

        demo_barber = User(
            full_name=full_name,
            email=email,
            hashed_password=hash_password(password),
            role="barber",
            is_active=True,
        )

        db.add(demo_barber)
        db.commit()
        db.refresh(demo_barber)

        print("\nDemo barber account created successfully.")
        print(f"ID: {demo_barber.id}")
        print(f"Name: {demo_barber.full_name}")
        print(f"Email: {demo_barber.email}")
        print(f"Role: {demo_barber.role}")
        print(f"Active: {demo_barber.is_active}")
        print("\nKeep the demo password somewhere secure.")

    except IntegrityError:
        db.rollback()
        raise SystemExit(
            "Database rejected the account. No account was created."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()

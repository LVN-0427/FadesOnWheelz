from datetime import time
from decimal import Decimal

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.service import Service
from app.models.barber_availability import BarberAvailability
from app.models.user import User


BARBER_ID = 10

SERVICES = [
    {
        "name": "Hairline / Beard Trim",
        "description": "Hairline touch-up or beard trimming.",
        "duration_minutes": 25,
        "price": Decimal("20.00"),
    },
    {
        "name": "Bald Haircut / Chiskop",
        "description": "Bald haircut or traditional chiskop.",
        "duration_minutes": 35,
        "price": Decimal("30.00"),
    },
    {
        "name": "Standard Haircut",
        "description": "Standard haircut.",
        "duration_minutes": 60,
        "price": Decimal("50.00"),
    },
    {
        "name": "Haircut and Dye",
        "description": "Haircut with hair dye.",
        "duration_minutes": 105,
        "price": Decimal("100.00"),
    },
    {
        "name": "Haircut and Bleach Dye",
        "description": "Haircut with bleach dye.",
        "duration_minutes": 105,
        "price": Decimal("150.00"),
    },
    {
        "name": "Haircut and Other Dye Colours",
        "description": "Haircut with other hair dye colours.",
        "duration_minutes": 105,
        "price": Decimal("200.00"),
    },
]

WORKING_HOURS = [
    {"day_of_week": day, "start_time": time(9, 0), "end_time": time(17, 0)}
    for day in range(5)
]

WORKING_HOURS.append(
    {
        "day_of_week": 5,
        "start_time": time(9, 0),
        "end_time": time(14, 0),
    }
)


def main():
    db = SessionLocal()

    try:
        barber = db.scalar(
            select(User).where(
                User.id == BARBER_ID,
                User.role == "barber",
                User.is_active.is_(True),
            )
        )

        if barber is None:
            raise SystemExit("Active demo barber account was not found.")

        print(f"Setting up demo data for {barber.full_name}...\n")

        services_created = 0
        availability_created = 0

        for service_data in SERVICES:
            existing_service = db.scalar(
                select(Service).where(
                    Service.name == service_data["name"]
                )
            )

            if existing_service:
                print(f"Service already exists: {service_data['name']}")
                continue

            db.add(Service(**service_data))
            services_created += 1
            print(f"Prepared service: {service_data['name']}")

        for slot in WORKING_HOURS:
            existing_slot = db.scalar(
                select(BarberAvailability).where(
                    BarberAvailability.barber_id == BARBER_ID,
                    BarberAvailability.day_of_week == slot["day_of_week"],
                    BarberAvailability.start_time == slot["start_time"],
                    BarberAvailability.end_time == slot["end_time"],
                )
            )

            if existing_slot:
                print(f"Availability already exists for day {slot['day_of_week']}")
                continue

            db.add(
                BarberAvailability(
                    barber_id=BARBER_ID,
                    day_of_week=slot["day_of_week"],
                    start_time=slot["start_time"],
                    end_time=slot["end_time"],
                    is_available=True,
                )
            )

            availability_created += 1

        db.commit()

        print("\n=== DEMO DATA SETUP COMPLETE ===")
        print(f"Services created: {services_created}")
        print(f"Availability slots created: {availability_created}")
        print("Sunday remains unavailable.")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

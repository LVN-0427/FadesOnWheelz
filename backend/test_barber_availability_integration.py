
from uuid import uuid4
from datetime import time

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.barber_availability import BarberAvailability
from app.core.security import hash_password


client = TestClient(app)

test_id = uuid4().hex[:12]

barber_email = f"test_barber_{test_id}@example.com"
second_barber_email = f"test_barber2_{test_id}@example.com"
customer_email = f"test_customer_{test_id}@example.com"

password = "TestPassword123!"

created_availability_ids = []

created_user_emails = [
    barber_email,
    second_barber_email,
    customer_email,
]

checks_passed = 0
checks_failed = 0


def check(description: str, condition: bool) -> None:
    global checks_passed, checks_failed

    if condition:
        checks_passed += 1
        print(f"PASSED: {description}")
    else:
        checks_failed += 1
        print(f"FAILED: {description}")


def create_barber(email: str) -> int:
    db = SessionLocal()

    try:
        barber = User(
            full_name="Integration Test Barber",
            email=email,
            hashed_password=hash_password(password),
            role="barber",
            is_active=True,
        )

        db.add(barber)
        db.commit()
        db.refresh(barber)

        return barber.id

    finally:
        db.close()


def create_customer() -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Integration Test Customer",
            "email": customer_email,
            "password": password,
        },
    )

    check(
        "Temporary customer registration",
        response.status_code == 201,
    )


def get_token(email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Login failed for {email}: "
            f"{response.status_code} {response.text}"
        )

    return response.json()["access_token"]


def create_availability_directly(
    barber_id: int,
    day_of_week: int,
    start_time: time,
    end_time: time,
    is_available: bool = True,
) -> int:
    db = SessionLocal()

    try:
        availability = BarberAvailability(
            barber_id=barber_id,
            day_of_week=day_of_week,
            start_time=start_time,
            end_time=end_time,
            is_available=is_available,
        )

        db.add(availability)
        db.commit()
        db.refresh(availability)

        return availability.id

    finally:
        db.close()


def cleanup() -> None:
    db = SessionLocal()

    try:
        if created_availability_ids:
            db.query(BarberAvailability).filter(
                BarberAvailability.id.in_(
                    created_availability_ids
                )
            ).delete(synchronize_session=False)

        db.query(User).filter(
            User.email.in_(created_user_emails)
        ).delete(synchronize_session=False)

        db.commit()

    except Exception:
        db.rollback()
        print("WARNING: Test data cleanup encountered an error.")
        raise

    finally:
        db.close()


try:
    print("\n========== BARBER AVAILABILITY TESTS ==========\n")

    # --------------------------------------------------
    # 1. Create temporary accounts
    # --------------------------------------------------

    barber_id = create_barber(barber_email)
    second_barber_id = create_barber(second_barber_email)

    check("First temporary barber created", barber_id > 0)
    check("Second temporary barber created", second_barber_id > 0)

    create_customer()

    barber_token = get_token(barber_email)
    second_barber_token = get_token(second_barber_email)
    customer_token = get_token(customer_email)

    barber_headers = {
        "Authorization": f"Bearer {barber_token}"
    }

    second_barber_headers = {
        "Authorization": f"Bearer {second_barber_token}"
    }

    customer_headers = {
        "Authorization": f"Bearer {customer_token}"
    }

    # --------------------------------------------------
    # 2. Authentication and access control
    # --------------------------------------------------

    response = client.get(
        "/api/v1/barber-availability/manage"
    )

    check(
        "Unauthenticated management access rejected",
        response.status_code == 401,
    )

    response = client.post(
        "/api/v1/barber-availability/",
        json={
            "day_of_week": 0,
            "start_time": "09:00",
            "end_time": "17:00",
        },
    )

    check(
        "Unauthenticated availability creation rejected",
        response.status_code == 401,
    )

    response = client.get(
        "/api/v1/barber-availability/manage",
        headers=customer_headers,
    )

    check(
        "Customer cannot access management endpoint",
        response.status_code == 403,
    )

    response = client.post(
        "/api/v1/barber-availability/",
        headers=customer_headers,
        json={
            "day_of_week": 0,
            "start_time": "09:00",
            "end_time": "17:00",
        },
    )

    check(
        "Customer cannot create availability",
        response.status_code == 403,
    )

    # --------------------------------------------------
    # 3. Barber creates an availability slot
    # --------------------------------------------------

    response = client.post(
        "/api/v1/barber-availability/",
        headers=barber_headers,
        json={
            "day_of_week": 0,
            "start_time": "09:00",
            "end_time": "12:00",
            "is_available": True,
            "barber_id": second_barber_id,
        },
    )

    check(
        "Barber can create availability",
        response.status_code == 201,
    )

    first_slot_id = None

    if response.status_code == 201:
        first_slot = response.json()
        first_slot_id = first_slot["id"]
        created_availability_ids.append(first_slot_id)

        check(
            "Availability belongs to authenticated barber",
            first_slot["barber_id"] == barber_id,
        )

        check(
            "Submitted barber_id cannot override ownership",
            first_slot["barber_id"] != second_barber_id,
        )

        check(
            "Created availability is marked available",
            first_slot["is_available"] is True,
        )

        check(
            "Correct day and working hours returned",
            first_slot["day_of_week"] == 0
            and first_slot["start_time"] == "09:00:00"
            and first_slot["end_time"] == "12:00:00",
        )

    # --------------------------------------------------
    # 4. Multiple slots on the same day
    # --------------------------------------------------

    response = client.post(
        "/api/v1/barber-availability/",
        headers=barber_headers,
        json={
            "day_of_week": 0,
            "start_time": "13:00",
            "end_time": "17:00",
            "is_available": False,
        },
    )

    check(
        "Barber can create another slot on the same day",
        response.status_code == 201,
    )

    unavailable_slot_id = None

    if response.status_code == 201:
        unavailable_slot_id = response.json()["id"]
        created_availability_ids.append(unavailable_slot_id)

        check(
            "Unavailable slot status is preserved",
            response.json()["is_available"] is False,
        )

    response = client.post(
        "/api/v1/barber-availability/",
        headers=barber_headers,
        json={
            "day_of_week": 0,
            "start_time": "18:00",
            "end_time": "20:00",
            "is_available": True,
        },
    )

    check(
        "A third slot can be created on the same day",
        response.status_code == 201,
    )

    third_slot_id = None

    if response.status_code == 201:
        third_slot_id = response.json()["id"]
        created_availability_ids.append(third_slot_id)

    # --------------------------------------------------
    # 5. Create another barber's record directly
    # --------------------------------------------------

    foreign_slot_id = create_availability_directly(
        barber_id=second_barber_id,
        day_of_week=1,
        start_time=time(9, 0),
        end_time=time(17, 0),
    )

    created_availability_ids.append(foreign_slot_id)

    check(
        "Second barber's test availability created",
        foreign_slot_id > 0,
    )

    # --------------------------------------------------
    # 6. Public availability listing
    # --------------------------------------------------

    response = client.get(
        "/api/v1/barber-availability/"
    )

    check(
        "Public availability listing is accessible",
        response.status_code == 200,
    )

    if response.status_code == 200:
        public_slots = response.json()
        public_ids = {item["id"] for item in public_slots}

        check(
            "Public listing includes available test slot",
            first_slot_id in public_ids,
        )

        check(
            "Public listing excludes unavailable test slot",
            unavailable_slot_id not in public_ids,
        )

        check(
            "Public listing contains only available records",
            all(
                item["is_available"] is True
                for item in public_slots
            ),
        )

    # --------------------------------------------------
    # 7. Barber management listing and ownership
    # --------------------------------------------------

    response = client.get(
        "/api/v1/barber-availability/manage",
        headers=barber_headers,
    )

    check(
        "Barber can retrieve their management schedule",
        response.status_code == 200,
    )

    if response.status_code == 200:
        managed_slots = response.json()
        managed_ids = {item["id"] for item in managed_slots}

        check(
            "Management listing includes available slots",
            first_slot_id in managed_ids,
        )

        check(
            "Management listing includes unavailable slots",
            unavailable_slot_id in managed_ids,
        )

        check(
            "Management listing includes multiple same-day slots",
            third_slot_id in managed_ids,
        )

        check(
            "Management listing excludes another barber's records",
            foreign_slot_id not in managed_ids,
        )

    response = client.get(
        "/api/v1/barber-availability/manage",
        headers=second_barber_headers,
    )

    check(
        "Second barber sees their own management schedule",
        response.status_code == 200
        and any(
            item["id"] == foreign_slot_id
            for item in response.json()
        ),
    )

    # --------------------------------------------------
    # 8. Availability creation validation
    # --------------------------------------------------

    invalid_payloads = [
        (
            "Day below valid range rejected",
            {
                "day_of_week": -1,
                "start_time": "09:00",
                "end_time": "17:00",
            },
        ),
        (
            "Day above valid range rejected",
            {
                "day_of_week": 7,
                "start_time": "09:00",
                "end_time": "17:00",
            },
        ),
        (
            "Start time equal to end time rejected",
            {
                "day_of_week": 1,
                "start_time": "09:00",
                "end_time": "09:00",
            },
        ),
        (
            "Start time after end time rejected",
            {
                "day_of_week": 1,
                "start_time": "17:00",
                "end_time": "09:00",
            },
        ),
    ]

    for description, payload in invalid_payloads:
        response = client.post(
            "/api/v1/barber-availability/",
            headers=barber_headers,
            json=payload,
        )

        check(
            description,
            response.status_code == 422,
        )

    # --------------------------------------------------
    # 9. Update validation
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/barber-availability/{first_slot_id}",
        headers=barber_headers,
        json={},
    )

    check(
        "Empty availability update rejected",
        response.status_code == 400,
    )

    for field in [
        "day_of_week",
        "start_time",
        "end_time",
        "is_available",
    ]:
        response = client.patch(
            f"/api/v1/barber-availability/{first_slot_id}",
            headers=barber_headers,
            json={field: None},
        )

        check(
            f"Explicit null {field} rejected",
            response.status_code == 422,
        )

    # --------------------------------------------------
    # 10. Partial update against existing time range
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/barber-availability/{first_slot_id}",
        headers=barber_headers,
        json={"start_time": "13:00"},
    )

    check(
        "Invalid single-field time update rejected",
        response.status_code == 422,
    )

    response = client.patch(
        f"/api/v1/barber-availability/{first_slot_id}",
        headers=barber_headers,
        json={"start_time": "10:00"},
    )

    check(
        "Valid start-time-only update accepted",
        response.status_code == 200,
    )

    if response.status_code == 200:
        updated_slot = response.json()

        check(
            "Existing end time remains unchanged",
            updated_slot["end_time"] == "12:00:00",
        )

        check(
            "New start time is saved",
            updated_slot["start_time"] == "10:00:00",
        )

    response = client.patch(
        f"/api/v1/barber-availability/{first_slot_id}",
        headers=barber_headers,
        json={"end_time": "11:00"},
    )

    check(
        "Valid end-time-only update accepted",
        response.status_code == 200
        and response.json()["end_time"] == "11:00:00",
    )

    response = client.patch(
        f"/api/v1/barber-availability/{first_slot_id}",
        headers=barber_headers,
        json={"day_of_week": 1},
    )

    check(
        "Day-of-week partial update accepted",
        response.status_code == 200
        and response.json()["day_of_week"] == 1,
    )

    # --------------------------------------------------
    # 11. Ownership protection
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/barber-availability/{first_slot_id}",
        headers=second_barber_headers,
        json={"is_available": False},
    )

    check(
        "Another barber cannot update this record",
        response.status_code == 404,
    )

    response = client.delete(
        f"/api/v1/barber-availability/{first_slot_id}",
        headers=second_barber_headers,
    )

    check(
        "Another barber cannot delete this record",
        response.status_code == 404,
    )

    # --------------------------------------------------
    # 12. Customer and unauthenticated management
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/barber-availability/{first_slot_id}",
        headers=customer_headers,
        json={"is_available": False},
    )

    check(
        "Customer cannot update availability",
        response.status_code == 403,
    )

    response = client.delete(
        f"/api/v1/barber-availability/{first_slot_id}",
        headers=customer_headers,
    )

    check(
        "Customer cannot delete availability",
        response.status_code == 403,
    )

    response = client.patch(
        f"/api/v1/barber-availability/{first_slot_id}",
        json={"is_available": False},
    )

    check(
        "Unauthenticated update rejected",
        response.status_code == 401,
    )

    response = client.delete(
        f"/api/v1/barber-availability/{first_slot_id}"
    )

    check(
        "Unauthenticated deletion rejected",
        response.status_code == 401,
    )

    # --------------------------------------------------
    # 13. Barber deletes their own availability
    # --------------------------------------------------

    response = client.delete(
        f"/api/v1/barber-availability/{third_slot_id}",
        headers=barber_headers,
    )

    check(
        "Barber can delete their own availability",
        response.status_code == 204,
    )

    db = SessionLocal()

    try:
        deleted_record = db.get(
            BarberAvailability,
            third_slot_id,
        )

        check(
            "Deleted availability no longer exists in PostgreSQL",
            deleted_record is None,
        )

    finally:
        db.close()

    response = client.delete(
        "/api/v1/barber-availability/999999999",
        headers=barber_headers,
    )

    check(
        "Deleting non-existent availability returns 404",
        response.status_code == 404,
    )

except Exception as exc:
    print("\nUNEXPECTED TEST ERROR:")
    print(repr(exc))
    raise

finally:
    cleanup()
    print("\nTemporary integration test records cleaned up.")

print("\n========== TEST SUMMARY ==========")
print(f"Passed: {checks_passed}")
print(f"Failed: {checks_failed}")
print(f"Total:  {checks_passed + checks_failed}")

if checks_failed:
    raise SystemExit(1)

print("\nALL BARBER AVAILABILITY TESTS PASSED.")

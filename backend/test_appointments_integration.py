
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.db.session import SessionLocal
from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.models.service import Service
from app.models.barber_availability import BarberAvailability
from app.models.appointment import Appointment


client = TestClient(app)

SA_TIMEZONE = ZoneInfo("Africa/Johannesburg")

test_id = uuid4().hex[:12]

customer_email = f"test_customer_{test_id}@example.com"
second_customer_email = f"test_customer2_{test_id}@example.com"

password = "TestPassword123!"

created_user_emails = [
    customer_email,
    second_customer_email,
]

created_appointment_ids = []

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


def create_customer(email: str) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Appointment Integration Customer",
            "email": email,
            "password": password,
        },
    )

    check(
        f"Temporary customer registered: {email}",
        response.status_code == 201,
    )

    if response.status_code != 201:
        raise RuntimeError(
            f"Customer registration failed: "
            f"{response.status_code} {response.text}"
        )


def get_customer_token(email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Customer login failed for {email}: "
            f"{response.status_code} {response.text}"
        )

    return response.json()["access_token"]


def get_demo_barber_and_service():
    db = SessionLocal()

    try:
        active_barbers = list(
            db.scalars(
                select(User).where(
                    User.role == "barber",
                    User.is_active.is_(True),
                )
            ).all()
        )

        if len(active_barbers) != 1:
            raise RuntimeError(
                "Expected exactly one active barber. "
                f"Found: {len(active_barbers)}"
            )

        barber = active_barbers[0]

        service = db.scalar(
            select(Service).where(
                Service.name == "Hairline / Beard Trim",
                Service.is_active.is_(True),
            )
        )

        if service is None:
            raise RuntimeError(
                "The active demo service "
                "'Hairline / Beard Trim' was not found."
            )

        return barber.id, service.id, service.duration_minutes

    finally:
        db.close()


def find_test_appointment_slot(
    barber_id: int,
    duration_minutes: int,
):
    """
    Find a future working day with enough free time
    for three consecutive test appointments.
    """

    db = SessionLocal()

    try:
        availability_slots = list(
            db.scalars(
                select(BarberAvailability).where(
                    BarberAvailability.barber_id == barber_id,
                    BarberAvailability.is_available.is_(True),
                )
            ).all()
        )

        if not availability_slots:
            raise RuntimeError(
                "The demo barber has no available working slots."
            )

        today = datetime.now(SA_TIMEZONE).date()

        # Three appointments require three service durations.
        required_minutes = duration_minutes * 3

        for day_offset in range(1, 31):
            candidate_date = today + timedelta(days=day_offset)

            matching_slots = [
                slot
                for slot in availability_slots
                if slot.day_of_week == candidate_date.weekday()
            ]

            for slot in matching_slots:
                start_datetime = datetime.combine(
                    candidate_date,
                    slot.start_time,
                )

                end_datetime = start_datetime + timedelta(
                    minutes=required_minutes
                )

                slot_end_datetime = datetime.combine(
                    candidate_date,
                    slot.end_time,
                )

                if end_datetime > slot_end_datetime:
                    continue

                # Avoid interfering with existing pending
                # or confirmed appointments.
                existing = list(
                    db.scalars(
                        select(Appointment).where(
                            Appointment.barber_id == barber_id,
                            Appointment.appointment_date == candidate_date,
                            Appointment.status.in_(
                                ("pending", "confirmed")
                            ),
                        )
                    ).all()
                )

                conflict = any(
                    appointment.start_time < end_datetime.time()
                    and appointment.end_time > start_datetime.time()
                    for appointment in existing
                )

                if not conflict:
                    return candidate_date, slot.start_time

        raise RuntimeError(
            "Could not find a suitable future availability slot "
            "within the next 30 days."
        )

    finally:
        db.close()


def add_minutes(value: time, minutes: int) -> time:
    result = (
        datetime.combine(date.today(), value)
        + timedelta(minutes=minutes)
    )

    return result.time().replace(microsecond=0)


def create_booking(
    headers: dict,
    service_id: int,
    appointment_date: date,
    start_time: time,
):
    response = client.post(
        "/api/v1/appointments/",
        headers=headers,
        json={
            "service_id": service_id,
            "appointment_date": appointment_date.isoformat(),
            "start_time": start_time.isoformat(),
            "service_address": "123 Integration Test Street, Bloemfontein",
            "notes": "Temporary appointment integration test",
        },
    )

    if response.status_code == 201:
        appointment_id = response.json()["id"]
        created_appointment_ids.append(appointment_id)

    return response


def cleanup() -> None:
    db = SessionLocal()

    try:
        if created_appointment_ids:
            db.query(Appointment).filter(
                Appointment.id.in_(created_appointment_ids)
            ).delete(synchronize_session=False)

        db.query(User).filter(
            User.email.in_(created_user_emails)
        ).delete(synchronize_session=False)

        db.commit()

    except Exception:
        db.rollback()
        print("WARNING: Appointment test cleanup encountered an error.")
        raise

    finally:
        db.close()


try:
    print("\n========== APPOINTMENT INTEGRATION TESTS ==========\n")

    # --------------------------------------------------
    # 1. Retrieve the existing demo barber and service
    # --------------------------------------------------

    barber_id, service_id, duration_minutes = (
        get_demo_barber_and_service()
    )

    check(
        "Exactly one active barber exists",
        barber_id > 0,
    )

    check(
        "Active demo service exists",
        service_id > 0,
    )

    check(
        "Demo service duration is valid",
        duration_minutes > 0,
    )

    appointment_date, first_start_time = (
        find_test_appointment_slot(
            barber_id,
            duration_minutes,
        )
    )

    second_start_time = add_minutes(
        first_start_time,
        duration_minutes,
    )

    third_start_time = add_minutes(
        first_start_time,
        duration_minutes * 2,
    )

    print(f"\nTest appointment date: {appointment_date}")
    print(f"First appointment: {first_start_time}")
    print(f"Second appointment: {second_start_time}")
    print(f"Third appointment: {third_start_time}\n")

    # --------------------------------------------------
    # 2. Create temporary customers and authentication
    # --------------------------------------------------

    create_customer(customer_email)
    create_customer(second_customer_email)

    customer_token = get_customer_token(customer_email)
    second_customer_token = get_customer_token(
        second_customer_email
    )

    # Create a token for the existing demo barber.
    barber_token = create_access_token(barber_id)

    customer_headers = {
        "Authorization": f"Bearer {customer_token}"
    }

    second_customer_headers = {
        "Authorization": f"Bearer {second_customer_token}"
    }

    barber_headers = {
        "Authorization": f"Bearer {barber_token}"
    }

    # --------------------------------------------------
    # 3. Authentication and role-based access
    # --------------------------------------------------

    response = client.post(
        "/api/v1/appointments/",
        json={},
    )

    check(
        "Unauthenticated booking rejected",
        response.status_code == 401,
    )

    response = client.get(
        "/api/v1/appointments/me"
    )

    check(
        "Unauthenticated customer appointment retrieval rejected",
        response.status_code == 401,
    )

    response = client.get(
        "/api/v1/appointments/"
    )

    check(
        "Unauthenticated barber appointment retrieval rejected",
        response.status_code == 401,
    )

    response = client.post(
    "/api/v1/appointments/",
    headers=barber_headers,
    json={
        "service_id": service_id,
        "appointment_date": appointment_date.isoformat(),
        "start_time": first_start_time.isoformat(),
        "service_address": "123 Integration Test Street, Bloemfontein",
        },
    )

    check(
        "Barber cannot create customer bookings",
        response.status_code == 403,
    )

    response = client.get(
        "/api/v1/appointments/me",
        headers=barber_headers,
    )

    check(
        "Barber cannot access customer-only listing",
        response.status_code == 403,
    )

    response = client.get(
        "/api/v1/appointments/",
        headers=customer_headers,
    )

    check(
        "Customer cannot access barber appointment listing",
        response.status_code == 403,
    )

    # --------------------------------------------------
    # 4. Customer creates the first appointment
    # --------------------------------------------------

    first_response = create_booking(
        customer_headers,
        service_id,
        appointment_date,
        first_start_time,
    )

    check(
        "Customer can create an appointment",
        first_response.status_code == 201,
    )

    first_appointment_id = None

    if first_response.status_code == 201:
        first_data = first_response.json()
        first_appointment_id = first_data["id"]

        check(
            "New appointment starts with pending status",
            first_data["status"] == "pending",
        )

        check(
            "Appointment belongs to authenticated customer",
            first_data["customer_id"] > 0,
        )

        check(
            "Appointment is assigned to the demo barber",
            first_data["barber_id"] == barber_id,
        )

        check(
            "Correct service is recorded",
            first_data["service_id"] == service_id,
        )

        check(
            "Service name is snapshotted",
            first_data["service_name"] == "Hairline / Beard Trim",
        )

        check(
            "Service duration is snapshotted",
            first_data["duration_minutes"] == duration_minutes,
        )

        check(
            "Appointment end time is calculated correctly",
            first_data["end_time"]
            == add_minutes(
                first_start_time,
                duration_minutes,
            ).isoformat(),
        )

        check(
            "Agreed service price is recorded",
            Decimal(str(first_data["agreed_price"])) >= Decimal("0"),
        )

        check(
            "Appointment address is saved",
            first_data["service_address"]
            == "123 Integration Test Street, Bloemfontein",
        )

        check(
            "Appointment notes are saved",
            first_data["notes"]
            == "Temporary appointment integration test",
        )

        check(
            "Password information is not returned",
            "hashed_password" not in first_data,
        )

    # --------------------------------------------------
    # 5. Booking validation
    # --------------------------------------------------

    invalid_payloads = [
        (
            "Non-existent service rejected",
            {
                "service_id": 999999999,
                "appointment_date": appointment_date.isoformat(),
                "start_time": first_start_time.isoformat(),
                "service_address": "123 Test Street, Bloemfontein",
            },
            404,
        ),
        (
            "Appointment outside working hours rejected",
            {
                "service_id": service_id,
                "appointment_date": appointment_date.isoformat(),
                "start_time": "00:00:00",
                "service_address": "123 Test Street, Bloemfontein",
            },
            409,
        ),
        (
            "Past appointment date rejected",
            {
                "service_id": service_id,
                "appointment_date": (
                    date.today() - timedelta(days=1)
                ).isoformat(),
                "start_time": "09:00:00",
                "service_address": "123 Test Street, Bloemfontein",
            },
            422,
        ),
        (
            "Appointment extending past midnight rejected",
            {
                "service_id": service_id,
                "appointment_date": appointment_date.isoformat(),
                "start_time": "23:50:00",
                "service_address": "123 Test Street, Bloemfontein",
            },
            422,
        ),
        (
            "Timezone-offset appointment time rejected",
            {
                "service_id": service_id,
                "appointment_date": appointment_date.isoformat(),
                "start_time": "09:00:00+02:00",
                "service_address": "123 Test Street, Bloemfontein",
            },
            422,
        ),
        (
            "Missing service ID rejected",
            {
                "appointment_date": appointment_date.isoformat(),
                "start_time": first_start_time.isoformat(),
                "service_address": "123 Test Street, Bloemfontein",
            },
            422,
        ),
        (
            "Blank service address rejected",
            {
                "service_id": service_id,
                "appointment_date": appointment_date.isoformat(),
                "start_time": first_start_time.isoformat(),
                "service_address": "   ",
            },
            422,
        ),
    ]

    for description, payload, expected_status in invalid_payloads:
        response = client.post(
            "/api/v1/appointments/",
            headers=second_customer_headers,
            json=payload,
        )

        check(
            description,
            response.status_code == expected_status,
        )

    # --------------------------------------------------
    # 6. Overlapping and back-to-back appointments
    # --------------------------------------------------

    overlap_start_time = add_minutes(
        first_start_time,
        10,
    )

    response = create_booking(
        second_customer_headers,
        service_id,
        appointment_date,
        overlap_start_time,
    )

    check(
        "Overlapping appointment is rejected",
        response.status_code == 409,
    )

    second_response = create_booking(
        second_customer_headers,
        service_id,
        appointment_date,
        second_start_time,
    )

    check(
        "Back-to-back appointment is accepted",
        second_response.status_code == 201,
    )

    second_appointment_id = None

    if second_response.status_code == 201:
        second_appointment_id = second_response.json()["id"]

        check(
            "Back-to-back appointment starts at previous end time",
            second_response.json()["start_time"]
            == add_minutes(
                first_start_time,
                duration_minutes,
            ).isoformat(),
        )

    # --------------------------------------------------
    # 7. Customer appointment retrieval and ownership
    # --------------------------------------------------

    response = client.get(
        "/api/v1/appointments/me",
        headers=customer_headers,
    )

    check(
        "Customer can retrieve their appointments",
        response.status_code == 200,
    )

    if response.status_code == 200 and first_appointment_id:
        customer_appointments = response.json()
        customer_appointment_ids = {
            item["id"] for item in customer_appointments
        }

        check(
            "Customer listing contains their first appointment",
            first_appointment_id in customer_appointment_ids,
        )

        check(
            "Customer listing excludes another customer's appointment",
            second_appointment_id not in customer_appointment_ids,
        )

    if first_appointment_id:
        response = client.get(
            f"/api/v1/appointments/{first_appointment_id}",
            headers=customer_headers,
        )

        check(
            "Customer can retrieve their individual appointment",
            response.status_code == 200,
        )

        response = client.get(
            f"/api/v1/appointments/{first_appointment_id}",
            headers=second_customer_headers,
        )

        check(
            "Customer cannot retrieve another customer's appointment",
            response.status_code == 403,
        )

        response = client.patch(
            f"/api/v1/appointments/{first_appointment_id}/cancel",
            headers=second_customer_headers,
        )

        check(
            "Customer cannot cancel another customer's appointment",
            response.status_code == 404,
        )

    # --------------------------------------------------
    # 8. Barber appointment retrieval
    # --------------------------------------------------

    response = client.get(
        "/api/v1/appointments/",
        headers=barber_headers,
    )

    check(
        "Barber can retrieve all appointments",
        response.status_code == 200,
    )

    if response.status_code == 200:
        barber_appointment_ids = {
            item["id"] for item in response.json()
        }

        check(
            "Barber listing includes the first test appointment",
            first_appointment_id in barber_appointment_ids,
        )

        check(
            "Barber listing includes the second test appointment",
            second_appointment_id in barber_appointment_ids,
        )

    if first_appointment_id:
        response = client.get(
            f"/api/v1/appointments/{first_appointment_id}",
            headers=barber_headers,
        )

        check(
            "Barber can retrieve an individual appointment",
            response.status_code == 200,
        )

    # --------------------------------------------------
    # 9. Appointment status transition validation
    # --------------------------------------------------

    if first_appointment_id:
        response = client.patch(
            f"/api/v1/appointments/{first_appointment_id}/status",
            headers=barber_headers,
            json={"status": "completed"},
        )

        check(
            "Pending appointment cannot be completed directly",
            response.status_code == 409,
        )

        response = client.patch(
            f"/api/v1/appointments/{first_appointment_id}/status",
            headers=customer_headers,
            json={"status": "confirmed"},
        )

        check(
            "Customer cannot change appointment status",
            response.status_code == 403,
        )

        response = client.patch(
            f"/api/v1/appointments/{first_appointment_id}/status",
            json={"status": "confirmed"},
        )

        check(
            "Unauthenticated status update rejected",
            response.status_code == 401,
        )

        response = client.patch(
            f"/api/v1/appointments/{first_appointment_id}/status",
            headers=barber_headers,
            json={"status": "invalid"},
        )

        check(
            "Invalid appointment status rejected",
            response.status_code == 422,
        )

    # --------------------------------------------------
    # 10. Barber confirms and completes first appointment
    # --------------------------------------------------

    if first_appointment_id:
        response = client.patch(
            f"/api/v1/appointments/{first_appointment_id}/status",
            headers=barber_headers,
            json={"status": "confirmed"},
        )

        check(
            "Barber can confirm a pending appointment",
            response.status_code == 200
            and response.json()["status"] == "confirmed",
        )

        response = client.patch(
            f"/api/v1/appointments/{first_appointment_id}/status",
            headers=barber_headers,
            json={"status": "completed"},
        )

        check(
            "Barber can complete a confirmed appointment",
            response.status_code == 200
            and response.json()["status"] == "completed",
        )

        response = client.patch(
            f"/api/v1/appointments/{first_appointment_id}/status",
            headers=barber_headers,
            json={"status": "cancelled"},
        )

        check(
            "Completed appointment cannot be cancelled",
            response.status_code == 409,
        )

        response = client.patch(
            f"/api/v1/appointments/{first_appointment_id}/cancel",
            headers=customer_headers,
        )

        check(
            "Customer cannot cancel a completed appointment",
            response.status_code == 409,
        )

    # --------------------------------------------------
    # 11. Customer cancels their own appointment
    # --------------------------------------------------

    if second_appointment_id:
        response = client.patch(
            f"/api/v1/appointments/{second_appointment_id}/cancel",
            headers=second_customer_headers,
        )

        check(
            "Customer can cancel their own pending appointment",
            response.status_code == 200
            and response.json()["status"] == "cancelled",
        )

        response = client.patch(
            f"/api/v1/appointments/{second_appointment_id}/cancel",
            headers=second_customer_headers,
        )

        check(
            "Repeated customer cancellation rejected",
            response.status_code == 409,
        )

        response = client.patch(
            f"/api/v1/appointments/{second_appointment_id}/status",
            headers=barber_headers,
            json={"status": "confirmed"},
        )

        check(
            "Cancelled appointment cannot be confirmed",
            response.status_code == 409,
        )

    # --------------------------------------------------
    # 12. Barber cancels a pending appointment
    # --------------------------------------------------

    third_response = create_booking(
        customer_headers,
        service_id,
        appointment_date,
        third_start_time,
    )

    check(
        "Third non-overlapping appointment can be created",
        third_response.status_code == 201,
    )

    third_appointment_id = None

    if third_response.status_code == 201:
        third_appointment_id = third_response.json()["id"]

        response = client.patch(
            f"/api/v1/appointments/{third_appointment_id}/status",
            headers=barber_headers,
            json={"status": "cancelled"},
        )

        check(
            "Barber can cancel a pending appointment",
            response.status_code == 200
            and response.json()["status"] == "cancelled",
        )

    # --------------------------------------------------
    # 13. Non-existent appointment
    # --------------------------------------------------

    response = client.get(
        "/api/v1/appointments/999999999",
        headers=customer_headers,
    )

    check(
        "Non-existent appointment returns 404",
        response.status_code == 404,
    )

    response = client.patch(
        "/api/v1/appointments/999999999/status",
        headers=barber_headers,
        json={"status": "confirmed"},
    )

    check(
        "Updating non-existent appointment returns 404",
        response.status_code == 404,
    )

    response = client.patch(
        "/api/v1/appointments/999999999/cancel",
        headers=customer_headers,
    )

    check(
        "Cancelling non-existent appointment returns 404",
        response.status_code == 404,
    )

    # --------------------------------------------------
    # 14. Verify database persistence
    # --------------------------------------------------

    db = SessionLocal()

    try:
        if first_appointment_id:
            completed_appointment = db.get(
                Appointment,
                first_appointment_id,
            )

            check(
                "Completed appointment is persisted in PostgreSQL",
                completed_appointment is not None
                and completed_appointment.status == "completed",
            )

        if second_appointment_id:
            cancelled_appointment = db.get(
                Appointment,
                second_appointment_id,
            )

            check(
                "Customer cancellation is persisted in PostgreSQL",
                cancelled_appointment is not None
                and cancelled_appointment.status == "cancelled",
            )

        if third_appointment_id:
            barber_cancelled_appointment = db.get(
                Appointment,
                third_appointment_id,
            )

            check(
                "Barber cancellation is persisted in PostgreSQL",
                barber_cancelled_appointment is not None
                and barber_cancelled_appointment.status == "cancelled",
            )

    finally:
        db.close()

except Exception as exc:
    print("\nUNEXPECTED TEST ERROR:")
    print(repr(exc))
    raise

finally:
    cleanup()
    print("\nTemporary appointment integration test records cleaned up.")

print("\n========== TEST SUMMARY ==========")
print(f"Passed: {checks_passed}")
print(f"Failed: {checks_failed}")
print(f"Total:  {checks_passed + checks_failed}")

if checks_failed:
    raise SystemExit(1)

print("\nALL APPOINTMENT INTEGRATION TESTS PASSED.")

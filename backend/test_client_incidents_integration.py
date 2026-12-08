from datetime import date, time, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import create_access_token, hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models.appointment import Appointment
from app.models.client_incident import ClientIncident
from app.models.service import Service
from app.models.user import User


# --------------------------------------------------
# Test configuration
# --------------------------------------------------

client = TestClient(app)

test_id = uuid4().hex[:10]

created_user_ids = []
created_appointment_ids = []
created_incident_ids = []

checks_passed = 0
checks_failed = 0


def check(description, condition):
    global checks_passed, checks_failed

    if condition:
        checks_passed += 1
        print(f"PASSED: {description}")
    else:
        checks_failed += 1
        print(f"FAILED: {description}")


def cleanup():
    """Delete only records created by this integration test."""

    db = SessionLocal()

    try:
        for incident_id in created_incident_ids:
            incident = db.get(ClientIncident, incident_id)

            if incident is not None:
                db.delete(incident)

        for appointment_id in created_appointment_ids:
            appointment = db.get(Appointment, appointment_id)

            if appointment is not None:
                db.delete(appointment)

        for user_id in created_user_ids:
            user = db.get(User, user_id)

            if user is not None:
                db.delete(user)

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# --------------------------------------------------
# Main integration tests
# --------------------------------------------------

try:
    print("\n========== CLIENT INCIDENT INTEGRATION TESTS ==========\n")

    db = SessionLocal()

    try:
        # ----------------------------------------------
        # 1. Retrieve demo barber and active service
        # ----------------------------------------------

        active_barbers = db.scalars(
            select(User).where(
                User.role == "barber",
                User.is_active.is_(True),
            )
        ).all()

        service = db.scalar(
            select(Service).where(
                Service.name == "Hairline / Beard Trim",
                Service.is_active.is_(True),
            )
        )

        check(
            "Exactly one active demo barber exists",
            len(active_barbers) == 1,
        )

        check(
            "Active test service exists",
            service is not None,
        )

        if len(active_barbers) != 1 or service is None:
            raise RuntimeError(
                "Demo barber or test service is unavailable."
            )

        demo_barber = active_barbers[0]

        # ----------------------------------------------
        # 2. Create temporary users
        # ----------------------------------------------

        password_hash = hash_password(
            "IntegrationTestPassword123!"
        )

        customer_one = User(
            full_name=f"Incident Customer One {test_id}",
            email=f"incident_customer_one_{test_id}@example.com",
            hashed_password=password_hash,
            role="customer",
            is_active=True,
        )

        customer_two = User(
            full_name=f"Incident Customer Two {test_id}",
            email=f"incident_customer_two_{test_id}@example.com",
            hashed_password=password_hash,
            role="customer",
            is_active=True,
        )

        other_barber = User(
            full_name=f"Incident Other Barber {test_id}",
            email=f"incident_barber_{test_id}@example.com",
            hashed_password=password_hash,
            role="barber",
            is_active=False,
        )

        db.add_all([
            customer_one,
            customer_two,
            other_barber,
        ])

        db.flush()

        created_user_ids.extend([
            customer_one.id,
            customer_two.id,
            other_barber.id,
        ])

        # ----------------------------------------------
        # 3. Create temporary appointments
        # ----------------------------------------------

        appointment_date = date.today() + timedelta(days=7)

        own_appointment = Appointment(
            customer_id=customer_one.id,
            barber_id=demo_barber.id,
            service_id=service.id,
            service_name=service.name,
            duration_minutes=service.duration_minutes,
            appointment_date=appointment_date,
            start_time=time(9, 0),
            end_time=time(9, 25),
            agreed_price=service.price,
            status="completed",
            service_address="Incident Test Address One",
            notes="Temporary incident integration test",
        )

        other_barber_appointment = Appointment(
            customer_id=customer_one.id,
            barber_id=other_barber.id,
            service_id=service.id,
            service_name=service.name,
            duration_minutes=service.duration_minutes,
            appointment_date=appointment_date,
            start_time=time(10, 0),
            end_time=time(10, 25),
            agreed_price=service.price,
            status="completed",
            service_address="Incident Test Address Two",
            notes="Temporary other barber appointment",
        )

        other_customer_appointment = Appointment(
            customer_id=customer_two.id,
            barber_id=demo_barber.id,
            service_id=service.id,
            service_name=service.name,
            duration_minutes=service.duration_minutes,
            appointment_date=appointment_date,
            start_time=time(11, 0),
            end_time=time(11, 25),
            agreed_price=service.price,
            status="completed",
            service_address="Incident Test Address Three",
            notes="Temporary other customer appointment",
        )

        db.add_all([
            own_appointment,
            other_barber_appointment,
            other_customer_appointment,
        ])

        db.flush()

        created_appointment_ids.extend([
            own_appointment.id,
            other_barber_appointment.id,
            other_customer_appointment.id,
        ])

        # ----------------------------------------------
        # 4. Create an incident belonging to another barber
        # ----------------------------------------------

        foreign_incident = ClientIncident(
            customer_id=customer_one.id,
            recorded_by=other_barber.id,
            appointment_id=other_barber_appointment.id,
            incident_type="missed_appointment",
            description="Temporary incident belonging to another barber.",
            incident_date=date.today(),
        )

        db.add(foreign_incident)
        db.commit()
        db.refresh(foreign_incident)

        created_incident_ids.append(foreign_incident.id)

        demo_barber_id = demo_barber.id
        customer_one_id = customer_one.id
        customer_two_id = customer_two.id
        other_barber_id = other_barber.id

        own_appointment_id = own_appointment.id
        other_barber_appointment_id = other_barber_appointment.id
        other_customer_appointment_id = other_customer_appointment.id
        foreign_incident_id = foreign_incident.id

    finally:
        db.close()

    # ----------------------------------------------
    # 5. Generate authentication headers
    # ----------------------------------------------

    barber_headers = {
        "Authorization": (
            f"Bearer {create_access_token(demo_barber_id)}"
        )
    }

    customer_headers = {
        "Authorization": (
            f"Bearer {create_access_token(customer_one_id)}"
        )
    }

    # ----------------------------------------------
    # 6. Authentication and role restrictions
    # ----------------------------------------------

    response = client.get("/api/v1/client-incidents/")

    check(
        "Unauthenticated incident listing returns 401",
        response.status_code == 401,
    )

    response = client.post(
        "/api/v1/client-incidents/",
        json={},
    )

    check(
        "Unauthenticated incident creation returns 401",
        response.status_code == 401,
    )

    response = client.get(
        "/api/v1/client-incidents/",
        headers=customer_headers,
    )

    check(
        "Customer cannot list client incidents",
        response.status_code == 403,
    )

    # Send a valid payload so the request reaches the role check.
    response = client.post(
        "/api/v1/client-incidents/",
        headers=customer_headers,
        json={
            "customer_id": customer_one_id,
            "incident_type": "other",
            "description": "This is a valid test incident description.",
            "incident_date": date.today().isoformat(),
        },
    )

    check(
        "Customer cannot create client incidents",
        response.status_code == 403,
    )

    # ----------------------------------------------
    # 7. Create an incident with an appointment
    # ----------------------------------------------

    create_payload = {
        "customer_id": customer_one_id,
        "appointment_id": own_appointment_id,
        "incident_type": "missed_appointment",
        "description": "Customer did not attend the scheduled appointment.",
        "incident_date": date.today().isoformat(),
    }

    response = client.post(
        "/api/v1/client-incidents/",
        headers=barber_headers,
        json=create_payload,
    )

    check(
        "Barber can create an incident with an appointment",
        response.status_code == 201,
    )

    first_incident_id = None

    if response.status_code == 201:
        data = response.json()
        first_incident_id = data["id"]
        created_incident_ids.append(first_incident_id)

        check(
            "Created incident references the correct customer",
            data["customer_id"] == customer_one_id,
        )

        check(
            "Recorded barber is taken from the authenticated account",
            data["recorded_by"] == demo_barber_id,
        )

        check(
            "Created incident references the correct appointment",
            data["appointment_id"] == own_appointment_id,
        )

        check(
            "Created incident contains the correct classification",
            data["incident_type"] == "missed_appointment",
        )

    # ----------------------------------------------
    # 8. Create an incident without an appointment
    # ----------------------------------------------

    response = client.post(
        "/api/v1/client-incidents/",
        headers=barber_headers,
        json={
            "customer_id": customer_one_id,
            "appointment_id": None,
            "incident_type": "other",
            "description": "Customer raised an issue outside a booking.",
            "incident_date": date.today().isoformat(),
        },
    )

    check(
        "Barber can create an incident without an appointment",
        response.status_code == 201,
    )

    second_incident_id = None

    if response.status_code == 201:
        second_incident_id = response.json()["id"]
        created_incident_ids.append(second_incident_id)

        check(
            "Incident without appointment stores null reference",
            response.json()["appointment_id"] is None,
        )

    # ----------------------------------------------
    # 9. Prevent forged recording ownership
    # ----------------------------------------------

    response = client.post(
        "/api/v1/client-incidents/",
        headers=barber_headers,
        json={
            "customer_id": customer_one_id,
            "recorded_by": other_barber_id,
            "appointment_id": None,
            "incident_type": "dispute",
            "description": "Testing that recording ownership cannot be forged.",
            "incident_date": date.today().isoformat(),
        },
    )

    check(
        "Forged recorded_by field cannot change ownership",
        response.status_code == 201
        and response.json()["recorded_by"] == demo_barber_id,
    )

    if response.status_code == 201:
        created_incident_ids.append(response.json()["id"])

    # ----------------------------------------------
    # 10. Customer and appointment validation
    # ----------------------------------------------

    response = client.post(
        "/api/v1/client-incidents/",
        headers=barber_headers,
        json={
            "customer_id": 999999999,
            "incident_type": "other",
            "description": "Testing a non-existent customer account.",
            "incident_date": date.today().isoformat(),
        },
    )

    check(
        "Non-existent customer returns 404",
        response.status_code == 404,
    )

    response = client.post(
        "/api/v1/client-incidents/",
        headers=barber_headers,
        json={
            "customer_id": other_barber_id,
            "incident_type": "other",
            "description": "Testing that a barber cannot be an incident customer.",
            "incident_date": date.today().isoformat(),
        },
    )

    check(
        "Barber account cannot be used as an incident customer",
        response.status_code == 404,
    )

    response = client.post(
        "/api/v1/client-incidents/",
        headers=barber_headers,
        json={
            "customer_id": customer_one_id,
            "appointment_id": other_barber_appointment_id,
            "incident_type": "other",
            "description": "Testing another barber's appointment.",
            "incident_date": date.today().isoformat(),
        },
    )

    check(
        "Appointment belonging to another barber returns 404",
        response.status_code == 404,
    )

    response = client.post(
        "/api/v1/client-incidents/",
        headers=barber_headers,
        json={
            "customer_id": customer_one_id,
            "appointment_id": other_customer_appointment_id,
            "incident_type": "other",
            "description": "Testing another customer's appointment.",
            "incident_date": date.today().isoformat(),
        },
    )

    check(
        "Appointment belonging to another customer returns 404",
        response.status_code == 404,
    )

    response = client.post(
        "/api/v1/client-incidents/",
        headers=barber_headers,
        json={
            "customer_id": customer_one_id,
            "appointment_id": 999999999,
            "incident_type": "other",
            "description": "Testing a non-existent appointment reference.",
            "incident_date": date.today().isoformat(),
        },
    )

    check(
        "Non-existent appointment returns 404",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 11. List incidents
    # ----------------------------------------------

    response = client.get(
        "/api/v1/client-incidents/",
        headers=barber_headers,
    )

    check(
        "Barber can list their own incidents",
        response.status_code == 200,
    )

    if response.status_code == 200:
        incidents = response.json()

        check(
            "Listing includes the barber's three API-created incidents",
            len(incidents) == 3
            and all(
                item["recorded_by"] == demo_barber_id
                for item in incidents
            ),
        )

        check(
            "Listing excludes another barber's incident",
            all(
                item["id"] != foreign_incident_id
                for item in incidents
            ),
        )

    # ----------------------------------------------
    # 12. Retrieve individual incidents
    # ----------------------------------------------

    if first_incident_id is not None:
        response = client.get(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
        )

        check(
            "Barber can retrieve their own incident",
            response.status_code == 200
            and response.json()["id"] == first_incident_id,
        )

        response = client.get(
            f"/api/v1/client-incidents/{first_incident_id}",
        )

        check(
            "Unauthenticated incident retrieval returns 401",
            response.status_code == 401,
        )

        response = client.get(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=customer_headers,
        )

        check(
            "Customer cannot retrieve an incident",
            response.status_code == 403,
        )

    response = client.get(
        f"/api/v1/client-incidents/{foreign_incident_id}",
        headers=barber_headers,
    )

    check(
        "Barber cannot retrieve another barber's incident",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 13. Update an incident
    # ----------------------------------------------

    if first_incident_id is not None:
        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
            json={
                "incident_type": "late_cancellation",
                "description": "Customer cancelled after the agreed notice period.",
                "incident_date": date.today().isoformat(),
            },
        )

        check(
            "Barber can update their own incident",
            response.status_code == 200,
        )

        if response.status_code == 200:
            data = response.json()

            check(
                "Incident update persists the new classification and description",
                data["incident_type"] == "late_cancellation"
                and data["description"] == (
                    "Customer cancelled after the agreed notice period."
                ),
            )

        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
            json={
                "appointment_id": None,
            },
        )

        check(
            "Optional appointment reference can be cleared",
            response.status_code == 200
            and response.json()["appointment_id"] is None,
        )

        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
            json={},
        )

        check(
            "Empty incident update returns 400",
            response.status_code == 400,
        )

        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
            json={
                "customer_id": customer_two_id,
                "recorded_by": other_barber_id,
                "description": "Ownership fields were ignored during this update.",
            },
        )

        check(
            "Forged ownership fields are ignored during updates",
            response.status_code == 200
            and response.json()["customer_id"] == customer_one_id
            and response.json()["recorded_by"] == demo_barber_id
            and response.json()["description"] == (
                "Ownership fields were ignored during this update."
            ),
        )

        # Recheck ownership and response after the ignored extra fields.
        response = client.get(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
        )

        check(
            "Incident ownership remains unchanged after forged update fields",
            response.status_code == 200
            and response.json()["customer_id"] == customer_one_id
            and response.json()["recorded_by"] == demo_barber_id,
        )

        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
            json={
                "incident_type": None,
            },
        )

        check(
            "Required incident type cannot be set to null",
            response.status_code == 422,
        )

        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
            json={
                "description": None,
            },
        )

        check(
            "Required incident description cannot be set to null",
            response.status_code == 422,
        )

        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
            json={
                "incident_date": None,
            },
        )

        check(
            "Required incident date cannot be set to null",
            response.status_code == 422,
        )

        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
            json={
                "description": "short",
            },
        )

        check(
            "Description shorter than ten characters returns 422",
            response.status_code == 422,
        )

        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=barber_headers,
            json={
                "incident_type": "invalid_type",
            },
        )

        check(
            "Invalid incident classification update returns 422",
            response.status_code == 422,
        )

        response = client.patch(
            f"/api/v1/client-incidents/{first_incident_id}",
            headers=customer_headers,
            json={
                "description": "Customer attempting to update an incident.",
            },
        )

        check(
            "Customer cannot update an incident",
            response.status_code == 403,
        )

    response = client.patch(
        f"/api/v1/client-incidents/{foreign_incident_id}",
        headers=barber_headers,
        json={
            "description": "Attempting to change another barber's incident.",
        },
    )

    check(
        "Barber cannot update another barber's incident",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 14. Invalid incident creation
    # ----------------------------------------------

    invalid_payloads = [
        (
            "Invalid incident classification returns 422",
            {
                "customer_id": customer_one_id,
                "incident_type": "invalid_type",
                "description": "Testing an invalid incident classification.",
                "incident_date": date.today().isoformat(),
            },
        ),
        (
            "Description shorter than ten characters returns 422",
            {
                "customer_id": customer_one_id,
                "incident_type": "other",
                "description": "Too short",
                "incident_date": date.today().isoformat(),
            },
        ),
        (
            "Blank description returns 422",
            {
                "customer_id": customer_one_id,
                "incident_type": "other",
                "description": "          ",
                "incident_date": date.today().isoformat(),
            },
        ),
        (
            "Missing incident date returns 422",
            {
                "customer_id": customer_one_id,
                "incident_type": "other",
                "description": "Testing a missing incident date.",
            },
        ),
        (
            "Invalid customer ID returns 422",
            {
                "customer_id": 0,
                "incident_type": "other",
                "description": "Testing an invalid customer identifier.",
                "incident_date": date.today().isoformat(),
            },
        ),
        (
            "Zero appointment ID returns 422",
            {
                "customer_id": customer_one_id,
                "appointment_id": 0,
                "incident_type": "other",
                "description": "Testing an invalid appointment identifier.",
                "incident_date": date.today().isoformat(),
            },
        ),
    ]

    for description, payload in invalid_payloads:
        response = client.post(
            "/api/v1/client-incidents/",
            headers=barber_headers,
            json=payload,
        )

        check(
            description,
            response.status_code == 422,
        )

    # ----------------------------------------------
    # 15. Delete incidents
    # ----------------------------------------------

    if second_incident_id is not None:
        response = client.delete(
            f"/api/v1/client-incidents/{second_incident_id}",
        )

        check(
            "Unauthenticated incident deletion returns 401",
            response.status_code == 401,
        )

        response = client.delete(
            f"/api/v1/client-incidents/{second_incident_id}",
            headers=customer_headers,
        )

        check(
            "Customer cannot delete an incident",
            response.status_code == 403,
        )

        response = client.delete(
            f"/api/v1/client-incidents/{second_incident_id}",
            headers=barber_headers,
        )

        check(
            "Barber can delete their own incident",
            response.status_code == 204,
        )

        response = client.get(
            f"/api/v1/client-incidents/{second_incident_id}",
            headers=barber_headers,
        )

        check(
            "Deleted incident can no longer be retrieved",
            response.status_code == 404,
        )

        response = client.delete(
            f"/api/v1/client-incidents/{second_incident_id}",
            headers=barber_headers,
        )

        check(
            "Deleting a non-existent incident returns 404",
            response.status_code == 404,
        )

    response = client.delete(
        f"/api/v1/client-incidents/{foreign_incident_id}",
        headers=barber_headers,
    )

    check(
        "Barber cannot delete another barber's incident",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 16. Non-existent incident checks
    # ----------------------------------------------

    response = client.get(
        "/api/v1/client-incidents/999999999",
        headers=barber_headers,
    )

    check(
        "Retrieving a non-existent incident returns 404",
        response.status_code == 404,
    )

    response = client.patch(
        "/api/v1/client-incidents/999999999",
        headers=barber_headers,
        json={
            "description": "Testing an unknown incident record.",
        },
    )

    check(
        "Updating a non-existent incident returns 404",
        response.status_code == 404,
    )

    response = client.delete(
        "/api/v1/client-incidents/999999999",
        headers=barber_headers,
    )

    check(
        "Deleting a non-existent incident returns 404",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 17. Verify PostgreSQL persistence
    # ----------------------------------------------

    db = SessionLocal()

    try:
        if first_incident_id is not None:
            saved_incident = db.get(
                ClientIncident,
                first_incident_id,
            )

            check(
                "Updated incident is persisted in PostgreSQL",
                saved_incident is not None
                and saved_incident.incident_type == "late_cancellation"
                and saved_incident.appointment_id is None
                and saved_incident.customer_id == customer_one_id
                and saved_incident.recorded_by == demo_barber_id,
            )

        if second_incident_id is not None:
            deleted_incident = db.get(
                ClientIncident,
                second_incident_id,
            )

            check(
                "Deleted incident is removed from PostgreSQL",
                deleted_incident is None,
            )

    finally:
        db.close()

except Exception as exc:
    print("\nUNEXPECTED TEST ERROR:")
    print(repr(exc))
    raise

finally:
    cleanup()
    print("\nTemporary client incident integration test records cleaned up.")

print("\n========== TEST SUMMARY ==========")
print(f"Passed: {checks_passed}")
print(f"Failed: {checks_failed}")
print(f"Total:  {checks_passed + checks_failed}")

if checks_failed:
    raise SystemExit(1)

print("\nALL CLIENT INCIDENT INTEGRATION TESTS PASSED.")

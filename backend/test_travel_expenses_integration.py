from datetime import date, time, timedelta
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.main import app
from app.models.appointment import Appointment
from app.models.service import Service
from app.models.travel_expense import TravelExpense
from app.models.user import User


# --------------------------------------------------
# Test configuration
# --------------------------------------------------

client = TestClient(app)

test_id = uuid4().hex[:10]

customer_email = f"travel_customer_{test_id}@example.com"
other_barber_email = f"travel_barber_{test_id}@example.com"

created_user_ids = []
created_appointment_ids = []
created_expense_ids = []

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
        for expense_id in created_expense_ids:
            expense = db.get(TravelExpense, expense_id)

            if expense is not None:
                db.delete(expense)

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
    print("\n========== TRAVEL EXPENSE INTEGRATION TESTS ==========\n")

    db = SessionLocal()

    try:
        # ----------------------------------------------
        # 1. Retrieve existing demo barber and service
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
                "Demo barber or test service is unavailable. "
                "Check the demo seed data before running these tests."
            )

        demo_barber = active_barbers[0]

        # ----------------------------------------------
        # 2. Create temporary customer and inactive barber
        # ----------------------------------------------

        customer = User(
            full_name=f"Travel Test Customer {test_id}",
            email=customer_email,
            hashed_password="integration-test-hash",
            role="customer",
            is_active=True,
        )

        other_barber = User(
            full_name=f"Travel Test Barber {test_id}",
            email=other_barber_email,
            hashed_password="integration-test-hash",
            role="barber",
            is_active=False,
        )

        db.add_all([customer, other_barber])
        db.flush()

        created_user_ids.extend([
            customer.id,
            other_barber.id,
        ])

        # ----------------------------------------------
        # 3. Create two temporary appointments directly
        # ----------------------------------------------

        appointment_date = date.today() + timedelta(days=7)

        own_appointment = Appointment(
            customer_id=customer.id,
            barber_id=demo_barber.id,
            service_id=service.id,
            service_name=service.name,
            duration_minutes=service.duration_minutes,
            appointment_date=appointment_date,
            start_time=time(9, 0),
            end_time=time(9, 25),
            agreed_price=service.price,
            status="completed",
            service_address="Integration Test Address",
            notes="Temporary travel expense integration test",
        )

        other_appointment = Appointment(
            customer_id=customer.id,
            barber_id=other_barber.id,
            service_id=service.id,
            service_name=service.name,
            duration_minutes=service.duration_minutes,
            appointment_date=appointment_date,
            start_time=time(10, 0),
            end_time=time(10, 25),
            agreed_price=service.price,
            status="completed",
            service_address="Other Barber Test Address",
            notes="Temporary ownership test",
        )

        db.add_all([
            own_appointment,
            other_appointment,
        ])

        db.flush()

        created_appointment_ids.extend([
            own_appointment.id,
            other_appointment.id,
        ])

        # ----------------------------------------------
        # 4. Create an expense belonging to the other barber
        # ----------------------------------------------

        foreign_expense = TravelExpense(
            appointment_id=other_appointment.id,
            expense_type="fuel",
            amount=Decimal("45.00"),
            distance_km=Decimal("8.50"),
            description="Temporary other barber expense",
            expense_date=date.today(),
        )

        db.add(foreign_expense)
        db.commit()
        db.refresh(foreign_expense)

        created_expense_ids.append(foreign_expense.id)

        own_appointment_id = own_appointment.id
        other_appointment_id = other_appointment.id
        foreign_expense_id = foreign_expense.id

        demo_barber_id = demo_barber.id
        customer_id = customer.id

    finally:
        db.close()

    # ----------------------------------------------
    # 5. Generate authentication headers
    # ----------------------------------------------

    barber_token = create_access_token(demo_barber_id)
    customer_token = create_access_token(customer_id)

    barber_headers = {
        "Authorization": f"Bearer {barber_token}"
    }

    customer_headers = {
        "Authorization": f"Bearer {customer_token}"
    }

    # ----------------------------------------------
    # 6. Authentication and role restrictions
    # ----------------------------------------------

    response = client.get("/api/v1/travel-expenses/")

    check(
        "Unauthenticated expense listing returns 401",
        response.status_code == 401,
    )

    response = client.post(
        "/api/v1/travel-expenses/",
        json={},
    )

    check(
        "Unauthenticated expense creation returns 401",
        response.status_code == 401,
    )

    response = client.get(
        "/api/v1/travel-expenses/",
        headers=customer_headers,
    )

    check(
        "Customer cannot list travel expenses",
        response.status_code == 403,
    )

    response = client.post(
        "/api/v1/travel-expenses/",
        headers=customer_headers,
        json={
            "appointment_id": own_appointment_id,
            "expense_type": "fuel",
            "amount": "50.00",
            "expense_date": date.today().isoformat(),
        },
    )

    check(
        "Customer cannot create travel expenses",
        response.status_code == 403,
    )

    # ----------------------------------------------
    # 7. Create an expense for the demo barber
    # ----------------------------------------------

    create_payload = {
        "appointment_id": own_appointment_id,
        "expense_type": "fuel",
        "amount": "85.50",
        "distance_km": "12.50",
        "description": "Fuel used for customer visit",
        "expense_date": date.today().isoformat(),
    }

    response = client.post(
        "/api/v1/travel-expenses/",
        headers=barber_headers,
        json=create_payload,
    )

    check(
        "Barber can create a travel expense",
        response.status_code == 201,
    )

    first_expense_id = None

    if response.status_code == 201:
        first_expense_id = response.json()["id"]
        created_expense_ids.append(first_expense_id)

        data = response.json()

        check(
            "Created expense references the correct appointment",
            data["appointment_id"] == own_appointment_id,
        )

        check(
            "Created expense has the correct type and amount",
            data["expense_type"] == "fuel"
            and Decimal(str(data["amount"])) == Decimal("85.50"),
        )

        check(
            "Created expense contains distance and description",
            Decimal(str(data["distance_km"])) == Decimal("12.50")
            and data["description"] == "Fuel used for customer visit",
        )

    # ----------------------------------------------
    # 8. Create a second expense for listing/deletion tests
    # ----------------------------------------------

    second_payload = {
        "appointment_id": own_appointment_id,
        "expense_type": "parking",
        "amount": "20.00",
        "expense_date": date.today().isoformat(),
    }

    response = client.post(
        "/api/v1/travel-expenses/",
        headers=barber_headers,
        json=second_payload,
    )

    check(
        "Barber can create a second expense for the same appointment",
        response.status_code == 201,
    )

    second_expense_id = None

    if response.status_code == 201:
        second_expense_id = response.json()["id"]
        created_expense_ids.append(second_expense_id)

    # ----------------------------------------------
    # 9. Appointment ownership restrictions
    # ----------------------------------------------

    response = client.post(
        "/api/v1/travel-expenses/",
        headers=barber_headers,
        json={
            "appointment_id": other_appointment_id,
            "expense_type": "fuel",
            "amount": "60.00",
            "expense_date": date.today().isoformat(),
        },
    )

    check(
        "Barber cannot create an expense for another barber's appointment",
        response.status_code == 404,
    )

    response = client.post(
        "/api/v1/travel-expenses/",
        headers=barber_headers,
        json={
            "appointment_id": 999999999,
            "expense_type": "fuel",
            "amount": "60.00",
            "expense_date": date.today().isoformat(),
        },
    )

    check(
        "Non-existent appointment returns 404",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 10. List expenses
    # ----------------------------------------------

    response = client.get(
        "/api/v1/travel-expenses/",
        headers=barber_headers,
    )

    check(
        "Barber can list travel expenses",
        response.status_code == 200,
    )

    if response.status_code == 200:
        expenses = response.json()

        check(
            "Expense listing contains only the barber's own expenses",
            len(expenses) == 2
            and all(
                item["appointment_id"] == own_appointment_id
                for item in expenses
            ),
        )

    # ----------------------------------------------
    # 11. Retrieve individual expenses
    # ----------------------------------------------

    if first_expense_id is not None:
        response = client.get(
            f"/api/v1/travel-expenses/{first_expense_id}",
            headers=barber_headers,
        )

        check(
            "Barber can retrieve their own expense",
            response.status_code == 200
            and response.json()["id"] == first_expense_id,
        )

        response = client.get(
            f"/api/v1/travel-expenses/{first_expense_id}",
        )

        check(
            "Unauthenticated expense retrieval returns 401",
            response.status_code == 401,
        )

        response = client.get(
            f"/api/v1/travel-expenses/{first_expense_id}",
            headers=customer_headers,
        )

        check(
            "Customer cannot retrieve an expense",
            response.status_code == 403,
        )

    response = client.get(
        f"/api/v1/travel-expenses/{foreign_expense_id}",
        headers=barber_headers,
    )

    check(
        "Barber cannot retrieve another barber's expense",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 12. Update an expense
    # ----------------------------------------------

    if first_expense_id is not None:
        response = client.patch(
            f"/api/v1/travel-expenses/{first_expense_id}",
            headers=barber_headers,
            json={
                "amount": "99.99",
                "expense_type": "toll",
            },
        )

        check(
            "Barber can update their own expense",
            response.status_code == 200,
        )

        if response.status_code == 200:
            data = response.json()

            check(
                "Expense update persists changed values",
                data["expense_type"] == "toll"
                and Decimal(str(data["amount"])) == Decimal("99.99"),
            )

        response = client.patch(
            f"/api/v1/travel-expenses/{first_expense_id}",
            headers=barber_headers,
            json={
                "distance_km": None,
                "description": None,
            },
        )

        check(
            "Optional distance and description can be cleared",
            response.status_code == 200
            and response.json()["distance_km"] is None
            and response.json()["description"] is None,
        )

        response = client.patch(
            f"/api/v1/travel-expenses/{first_expense_id}",
            headers=barber_headers,
            json={},
        )

        check(
            "Empty expense update returns 400",
            response.status_code == 400,
        )

        response = client.patch(
            f"/api/v1/travel-expenses/{first_expense_id}",
            headers=barber_headers,
            json={
                "amount": "0",
            },
        )

        check(
            "Updating an expense with zero amount returns 422",
            response.status_code == 422,
        )

        response = client.patch(
            f"/api/v1/travel-expenses/{first_expense_id}",
            headers=customer_headers,
            json={
                "amount": "120.00",
            },
        )

        check(
            "Customer cannot update a travel expense",
            response.status_code == 403,
        )

    response = client.patch(
        f"/api/v1/travel-expenses/{foreign_expense_id}",
        headers=barber_headers,
        json={
            "amount": "100.00",
        },
    )

    check(
        "Barber cannot update another barber's expense",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 13. Invalid expense creation
    # ----------------------------------------------

    invalid_payloads = [
        (
            "Invalid expense type returns 422",
            {
                "appointment_id": own_appointment_id,
                "expense_type": "airfare",
                "amount": "50.00",
                "expense_date": date.today().isoformat(),
            },
        ),
        (
            "Zero expense amount returns 422",
            {
                "appointment_id": own_appointment_id,
                "expense_type": "fuel",
                "amount": "0",
                "expense_date": date.today().isoformat(),
            },
        ),
        (
            "Negative expense amount returns 422",
            {
                "appointment_id": own_appointment_id,
                "expense_type": "fuel",
                "amount": "-10.00",
                "expense_date": date.today().isoformat(),
            },
        ),
        (
            "Negative distance returns 422",
            {
                "appointment_id": own_appointment_id,
                "expense_type": "fuel",
                "amount": "50.00",
                "distance_km": "-5",
                "expense_date": date.today().isoformat(),
            },
        ),
        (
            "Invalid appointment ID returns 422",
            {
                "appointment_id": 0,
                "expense_type": "fuel",
                "amount": "50.00",
                "expense_date": date.today().isoformat(),
            },
        ),
        (
            "Missing required expense date returns 422",
            {
                "appointment_id": own_appointment_id,
                "expense_type": "fuel",
                "amount": "50.00",
            },
        ),
    ]

    for description, payload in invalid_payloads:
        response = client.post(
            "/api/v1/travel-expenses/",
            headers=barber_headers,
            json=payload,
        )

        check(
            description,
            response.status_code == 422,
        )

    # ----------------------------------------------
    # 14. Delete expenses
    # ----------------------------------------------

    if second_expense_id is not None:
        response = client.delete(
            f"/api/v1/travel-expenses/{second_expense_id}",
        )

        check(
            "Unauthenticated expense deletion returns 401",
            response.status_code == 401,
        )

        response = client.delete(
            f"/api/v1/travel-expenses/{second_expense_id}",
            headers=customer_headers,
        )

        check(
            "Customer cannot delete a travel expense",
            response.status_code == 403,
        )

        response = client.delete(
            f"/api/v1/travel-expenses/{second_expense_id}",
            headers=barber_headers,
        )

        check(
            "Barber can delete their own expense",
            response.status_code == 204,
        )

        response = client.get(
            f"/api/v1/travel-expenses/{second_expense_id}",
            headers=barber_headers,
        )

        check(
            "Deleted expense can no longer be retrieved",
            response.status_code == 404,
        )

        response = client.delete(
            f"/api/v1/travel-expenses/{second_expense_id}",
            headers=barber_headers,
        )

        check(
            "Deleting a non-existent expense returns 404",
            response.status_code == 404,
        )

    response = client.delete(
        f"/api/v1/travel-expenses/{foreign_expense_id}",
        headers=barber_headers,
    )

    check(
        "Barber cannot delete another barber's expense",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 15. Non-existent expense checks
    # ----------------------------------------------

    response = client.get(
        "/api/v1/travel-expenses/999999999",
        headers=barber_headers,
    )

    check(
        "Retrieving a non-existent expense returns 404",
        response.status_code == 404,
    )

    response = client.patch(
        "/api/v1/travel-expenses/999999999",
        headers=barber_headers,
        json={
            "amount": "100.00",
        },
    )

    check(
        "Updating a non-existent expense returns 404",
        response.status_code == 404,
    )

    response = client.delete(
        "/api/v1/travel-expenses/999999999",
        headers=barber_headers,
    )

    check(
        "Deleting a non-existent expense returns 404",
        response.status_code == 404,
    )

    # ----------------------------------------------
    # 16. Verify database persistence
    # ----------------------------------------------

    db = SessionLocal()

    try:
        if first_expense_id is not None:
            saved_expense = db.get(
                TravelExpense,
                first_expense_id,
            )

            check(
                "Updated expense is persisted in PostgreSQL",
                saved_expense is not None
                and saved_expense.expense_type == "toll"
                and saved_expense.amount == Decimal("99.99")
                and saved_expense.distance_km is None
                and saved_expense.description is None,
            )

        if second_expense_id is not None:
            deleted_expense = db.get(
                TravelExpense,
                second_expense_id,
            )

            check(
                "Deleted expense is removed from PostgreSQL",
                deleted_expense is None,
            )

    finally:
        db.close()

except Exception as exc:
    print("\nUNEXPECTED TEST ERROR:")
    print(repr(exc))
    raise

finally:
    cleanup()
    print("\nTemporary travel expense integration test records cleaned up.")

print("\n========== TEST SUMMARY ==========")
print(f"Passed: {checks_passed}")
print(f"Failed: {checks_failed}")
print(f"Total:  {checks_passed + checks_failed}")

if checks_failed:
    raise SystemExit(1)

print("\nALL TRAVEL EXPENSE INTEGRATION TESTS PASSED.")
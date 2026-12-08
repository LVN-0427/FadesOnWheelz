
from uuid import uuid4
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.service import Service
from app.core.security import hash_password


client = TestClient(app)

test_id = uuid4().hex[:12]

barber_email = f"test_barber_{test_id}@example.com"
customer_email = f"test_customer_{test_id}@example.com"

password = "TestPassword123!"

service_name = f"Integration Test Haircut {test_id}"
duplicate_service_name = f"Integration Test Trim {test_id}"

created_service_ids = []
created_user_emails = [barber_email, customer_email]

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


def create_barber() -> int:
    db = SessionLocal()

    try:
        barber = User(
            full_name="Integration Test Barber",
            email=barber_email,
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


def create_customer() -> str:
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

    return customer_email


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
            f"Login failed for {email}: {response.status_code} "
            f"{response.text}"
        )

    return response.json()["access_token"]


def create_service_directly(
    name: str,
    is_active: bool,
) -> int:
    db = SessionLocal()

    try:
        service = Service(
            name=name,
            description="Temporary integration test service",
            duration_minutes=30,
            price=Decimal("100.00"),
            is_active=is_active,
        )

        db.add(service)
        db.commit()
        db.refresh(service)

        return service.id

    finally:
        db.close()


def cleanup() -> None:
    db = SessionLocal()

    try:
        if created_service_ids:
            db.query(Service).filter(
                Service.id.in_(created_service_ids)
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
    print("\n========== SERVICE INTEGRATION TESTS ==========\n")

    # --------------------------------------------------
    # 1. Create temporary accounts
    # --------------------------------------------------

    barber_id = create_barber()
    check("Temporary barber account created", barber_id > 0)

    create_customer()

    barber_token = get_token(barber_email)
    customer_token = get_token(customer_email)

    barber_headers = {
        "Authorization": f"Bearer {barber_token}"
    }

    customer_headers = {
        "Authorization": f"Bearer {customer_token}"
    }

    # --------------------------------------------------
    # 2. Authentication and access control
    # --------------------------------------------------

    response = client.post(
        "/api/v1/services/",
        json={
            "name": service_name,
            "duration_minutes": 30,
            "price": "100.00",
        },
    )

    check(
        "Unauthenticated service creation rejected",
        response.status_code == 401,
    )

    response = client.post(
        "/api/v1/services/",
        headers=customer_headers,
        json={
            "name": service_name,
            "duration_minutes": 30,
            "price": "100.00",
        },
    )

    check(
        "Customer cannot create services",
        response.status_code == 403,
    )

    # --------------------------------------------------
    # 3. Barber creates a service
    # --------------------------------------------------

    response = client.post(
        "/api/v1/services/",
        headers=barber_headers,
        json={
            "name": service_name,
            "description": "Temporary service for integration testing",
            "duration_minutes": 45,
            "price": "150.00",
        },
    )

    check(
        "Barber can create a service",
        response.status_code == 201,
    )

    service_id = None

    if response.status_code == 201:
        service_data = response.json()
        service_id = service_data["id"]
        created_service_ids.append(service_id)

        check(
            "Created service is active",
            service_data["is_active"] is True,
        )

        check(
            "Created service has the correct name",
            service_data["name"] == service_name,
        )

        check(
            "Created service has the correct price",
            Decimal(str(service_data["price"])) == Decimal("150.00"),
        )

        check(
            "Password information is not returned",
            "hashed_password" not in service_data,
        )

    # --------------------------------------------------
    # 4. Duplicate service name
    # --------------------------------------------------

    response = client.post(
        "/api/v1/services/",
        headers=barber_headers,
        json={
            "name": service_name,
            "duration_minutes": 30,
            "price": "100.00",
        },
    )

    check(
        "Duplicate service name rejected",
        response.status_code == 409,
    )

    # --------------------------------------------------
    # 5. Invalid service creation data
    # --------------------------------------------------

    invalid_payloads = [
        (
            "Zero duration rejected",
            {
                "name": f"Invalid Duration {test_id}",
                "duration_minutes": 0,
                "price": "100.00",
            },
        ),
        (
            "Negative price rejected",
            {
                "name": f"Invalid Price {test_id}",
                "duration_minutes": 30,
                "price": "-10.00",
            },
        ),
        (
            "Blank service name rejected",
            {
                "name": "   ",
                "duration_minutes": 30,
                "price": "100.00",
            },
        ),
        (
            "Price with excessive decimal places rejected",
            {
                "name": f"Invalid Decimal {test_id}",
                "duration_minutes": 30,
                "price": "100.999",
            },
        ),
    ]

    for description, payload in invalid_payloads:
        response = client.post(
            "/api/v1/services/",
            headers=barber_headers,
            json=payload,
        )

        check(description, response.status_code == 422)

    # --------------------------------------------------
    # 6. Public service retrieval
    # --------------------------------------------------

    response = client.get("/api/v1/services/")

    check(
        "Public service listing is accessible",
        response.status_code == 200,
    )

    if response.status_code == 200:
        listed_services = response.json()

        check(
            "New active service appears in public listing",
            any(item["id"] == service_id for item in listed_services),
        )

        check(
            "Public listing contains only active services",
            all(item["is_active"] is True for item in listed_services),
        )

    response = client.get(
        f"/api/v1/services/{service_id}"
    )

    check(
        "Public retrieval of an active service succeeds",
        response.status_code == 200,
    )

    response = client.get(
        "/api/v1/services/999999999"
    )

    check(
        "Non-existent service returns 404",
        response.status_code == 404,
    )

    # --------------------------------------------------
    # 7. Customer cannot update or deactivate services
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/services/{service_id}",
        headers=customer_headers,
        json={"price": "200.00"},
    )

    check(
        "Customer cannot update services",
        response.status_code == 403,
    )

    response = client.patch(
        f"/api/v1/services/{service_id}/deactivate",
        headers=customer_headers,
    )

    check(
        "Customer cannot deactivate services",
        response.status_code == 403,
    )

    # --------------------------------------------------
    # 8. Unauthenticated management requests
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/services/{service_id}",
        json={"price": "200.00"},
    )

    check(
        "Unauthenticated service update rejected",
        response.status_code == 401,
    )

    response = client.patch(
        f"/api/v1/services/{service_id}/deactivate"
    )

    check(
        "Unauthenticated service deactivation rejected",
        response.status_code == 401,
    )

    # --------------------------------------------------
    # 9. Service update validation
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/services/{service_id}",
        headers=barber_headers,
        json={},
    )

    check(
        "Empty service update rejected",
        response.status_code == 400,
    )

    response = client.patch(
        f"/api/v1/services/{service_id}",
        headers=barber_headers,
        json={"name": None},
    )

    check(
        "Null service name rejected",
        response.status_code == 422,
    )

    response = client.patch(
        f"/api/v1/services/{service_id}",
        headers=barber_headers,
        json={"duration_minutes": None},
    )

    check(
        "Null service duration rejected",
        response.status_code == 422,
    )

    response = client.patch(
        f"/api/v1/services/{service_id}",
        headers=barber_headers,
        json={"price": None},
    )

    check(
        "Null service price rejected",
        response.status_code == 422,
    )

    response = client.patch(
        f"/api/v1/services/{service_id}",
        headers=barber_headers,
        json={"is_active": False},
    )

    check(
        "Generic update cannot change active status",
        response.status_code == 400,
    )

    # --------------------------------------------------
    # 10. Successful partial update
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/services/{service_id}",
        headers=barber_headers,
        json={"price": "200.00"},
    )

    check(
        "Barber can update service price",
        response.status_code == 200,
    )

    if response.status_code == 200:
        updated_data = response.json()

        check(
            "Updated price is persisted",
            Decimal(str(updated_data["price"])) == Decimal("200.00"),
        )

        check(
            "Omitted service name remains unchanged",
            updated_data["name"] == service_name,
        )

        check(
            "Omitted duration remains unchanged",
            updated_data["duration_minutes"] == 45,
        )

    # --------------------------------------------------
    # 11. Clear optional description
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/services/{service_id}",
        headers=barber_headers,
        json={"description": None},
    )

    check(
        "Service description can be cleared",
        response.status_code == 200
        and response.json()["description"] is None,
    )

    # --------------------------------------------------
    # 12. Duplicate name during update
    # --------------------------------------------------

    response = client.post(
        "/api/v1/services/",
        headers=barber_headers,
        json={
            "name": duplicate_service_name,
            "duration_minutes": 30,
            "price": "80.00",
        },
    )

    check(
        "Second service created for update tests",
        response.status_code == 201,
    )

    second_service_id = None

    if response.status_code == 201:
        second_service_id = response.json()["id"]
        created_service_ids.append(second_service_id)

        response = client.patch(
            f"/api/v1/services/{second_service_id}",
            headers=barber_headers,
            json={"name": service_name},
        )

        check(
            "Duplicate name during update rejected",
            response.status_code == 409,
        )

    # --------------------------------------------------
    # 13. Service deactivation
    # --------------------------------------------------

    response = client.patch(
        f"/api/v1/services/{service_id}/deactivate",
        headers=barber_headers,
    )

    check(
        "Barber can deactivate a service",
        response.status_code == 200
        and response.json()["is_active"] is False,
    )

    db = SessionLocal()

    try:
        inactive_service = db.get(Service, service_id)

        check(
            "Deactivated service remains stored in PostgreSQL",
            inactive_service is not None
            and inactive_service.is_active is False,
        )

    finally:
        db.close()

    response = client.get("/api/v1/services/")

    if response.status_code == 200:
        check(
            "Deactivated service disappears from public listing",
            all(item["id"] != service_id for item in response.json()),
        )
    else:
        check(
            "Public listing remains accessible after deactivation",
            False,
        )

    response = client.get(
        f"/api/v1/services/{service_id}"
    )

    check(
        "Deactivated service cannot be publicly retrieved",
        response.status_code == 404,
    )

    response = client.patch(
        f"/api/v1/services/{service_id}/deactivate",
        headers=barber_headers,
    )

    check(
        "Repeated deactivation rejected",
        response.status_code == 409,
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

print("\nALL SERVICE INTEGRATION TESTS PASSED.")

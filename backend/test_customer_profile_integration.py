from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models.customer_profile import CustomerProfile
from app.models.user import User


client = TestClient(app)
db = SessionLocal()

unique_id = uuid4().hex

customer_one_email = f"customer-one-{unique_id}@example.com"
customer_two_email = f"customer-two-{unique_id}@example.com"
barber_email = f"barber-{unique_id}@example.com"

test_password = "SecureTestPassword123!"

created_user_ids = []
created_profile_ids = []


def check(condition: bool, description: str) -> None:
    if not condition:
        raise AssertionError(f"FAILED: {description}")

    print(f"PASSED: {description}")


def register_customer(email: str, full_name: str) -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": test_password,
        },
    )

    check(
        response.status_code == 201,
        f"Temporary customer account registered: {email}",
    )

    user_data = response.json()
    created_user_ids.append(user_data["id"])

    return user_data


def login(email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": test_password,
        },
    )

    check(
        response.status_code == 200,
        f"Temporary account login successful: {email}",
    )

    return response.json()["access_token"]


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


try:
    print("\n========== CUSTOMER PROFILE INTEGRATION TESTS ==========\n")

    # 1. Create two temporary customer accounts.
    customer_one = register_customer(
        customer_one_email,
        "Customer One Test",
    )

    customer_two = register_customer(
        customer_two_email,
        "Customer Two Test",
    )

    customer_one_id = customer_one["id"]
    customer_two_id = customer_two["id"]

    # 2. Create a temporary barber account directly in the database.
    barber = User(
        full_name="Barber Test Account",
        email=barber_email,
        hashed_password=hash_password(test_password),
        role="barber",
        is_active=True,
    )

    db.add(barber)
    db.commit()
    db.refresh(barber)

    barber_id = barber.id
    created_user_ids.append(barber_id)

    check(
        barber.role == "barber",
        "Temporary barber account created",
    )

    # 3. Obtain authentication tokens.
    customer_one_token = login(customer_one_email)
    customer_two_token = login(customer_two_email)
    barber_token = login(barber_email)

    # 4. Reject unauthenticated profile requests.
    unauthenticated_create = client.post(
        "/api/v1/customer-profiles/",
        json={"phone_number": "+27123456789"},
    )

    check(
        unauthenticated_create.status_code == 401,
        "Unauthenticated profile creation returns HTTP 401",
    )

    unauthenticated_get = client.get(
        "/api/v1/customer-profiles/me",
    )

    check(
        unauthenticated_get.status_code == 401,
        "Unauthenticated profile retrieval returns HTTP 401",
    )

    unauthenticated_update = client.patch(
        "/api/v1/customer-profiles/me",
        json={"address": "Updated test address"},
    )

    check(
        unauthenticated_update.status_code == 401,
        "Unauthenticated profile update returns HTTP 401",
    )

    # 5. Confirm a customer without a profile receives HTTP 404.
    missing_profile_response = client.get(
        "/api/v1/customer-profiles/me",
        headers=auth_header(customer_two_token),
    )

    check(
        missing_profile_response.status_code == 404,
        "Customer without a profile receives HTTP 404",
    )

    # 6. Create customer one's profile.
    create_response = client.post(
        "/api/v1/customer-profiles/",
        headers=auth_header(customer_one_token),
        json={
            "phone_number": "+27 82 123 4567",
            "address": "12 Test Street, Johannesburg",
            "user_id": customer_two_id,
        },
    )

    check(
        create_response.status_code == 201,
        "Customer profile creation returns HTTP 201",
    )

    profile_data = create_response.json()
    profile_id = profile_data["id"]
    created_profile_ids.append(profile_id)

    check(
        profile_data["user_id"] == customer_one_id,
        "Backend assigns the authenticated user's ID",
    )

    check(
        profile_data["user_id"] != customer_two_id,
        "Submitted user_id cannot assign another customer's profile",
    )

    check(
        profile_data["phone_number"] == "+27 82 123 4567",
        "Profile stores the submitted phone number",
    )

    check(
        profile_data["address"] == "12 Test Street, Johannesburg",
        "Profile stores the submitted address",
    )

    # 7. Reject duplicate profile creation.
    duplicate_response = client.post(
        "/api/v1/customer-profiles/",
        headers=auth_header(customer_one_token),
        json={
            "phone_number": "+27 83 111 2222",
            "address": "Duplicate address",
        },
    )

    check(
        duplicate_response.status_code == 409,
        "Duplicate profile creation returns HTTP 409",
    )

    # 8. Retrieve the authenticated customer's profile.
    get_response = client.get(
        "/api/v1/customer-profiles/me",
        headers=auth_header(customer_one_token),
    )

    check(
        get_response.status_code == 200,
        "Profile retrieval returns HTTP 200",
    )

    check(
        get_response.json()["id"] == profile_id,
        "Customer retrieves their own profile",
    )

    # 9. Create customer two's own profile.
    customer_two_create = client.post(
        "/api/v1/customer-profiles/",
        headers=auth_header(customer_two_token),
        json={
            "phone_number": "+27 84 555 6666",
            "address": "25 Another Street, Pretoria",
        },
    )

    check(
        customer_two_create.status_code == 201,
        "Second customer can create their own profile",
    )

    customer_two_profile = customer_two_create.json()
    created_profile_ids.append(customer_two_profile["id"])

    check(
        customer_two_profile["user_id"] == customer_two_id,
        "Second profile belongs to the second customer",
    )

    check(
        customer_two_profile["id"] != profile_id,
        "Each customer has a separate profile",
    )

    # 10. Confirm the first customer cannot access the second profile.
    customer_one_get = client.get(
        "/api/v1/customer-profiles/me",
        headers=auth_header(customer_one_token),
    )

    check(
        customer_one_get.json()["id"] == profile_id,
        "First customer continues to retrieve only their own profile",
    )

    # 11. Test a partial update.
    partial_update = client.patch(
        "/api/v1/customer-profiles/me",
        headers=auth_header(customer_one_token),
        json={
            "phone_number": "+27 82 999 8888",
        },
    )

    check(
        partial_update.status_code == 200,
        "Partial profile update returns HTTP 200",
    )

    updated_data = partial_update.json()

    check(
        updated_data["phone_number"] == "+27 82 999 8888",
        "Submitted phone number is updated",
    )

    check(
        updated_data["address"] == "12 Test Street, Johannesburg",
        "Omitted address remains unchanged",
    )

    # 12. Test explicitly clearing a nullable field.
    clear_address = client.patch(
        "/api/v1/customer-profiles/me",
        headers=auth_header(customer_one_token),
        json={"address": None},
    )

    check(
        clear_address.status_code == 200,
        "Explicit null update returns HTTP 200",
    )

    check(
        clear_address.json()["address"] is None,
        "Explicit null clears the address",
    )

    # 13. Reject an empty update.
    empty_update = client.patch(
        "/api/v1/customer-profiles/me",
        headers=auth_header(customer_one_token),
        json={},
    )

    check(
        empty_update.status_code == 400,
        "Empty profile update returns HTTP 400",
    )

    # 14. Reject invalid phone numbers.
    invalid_phone = client.post(
        "/api/v1/customer-profiles/",
        headers=auth_header(customer_two_token),
        json={
            "phone_number": "invalid-phone-number",
            "address": "Test address",
        },
    )

    check(
        invalid_phone.status_code == 422,
        "Invalid phone number returns HTTP 422",
    )

    # 15. Reject barber access to customer profile endpoints.
    barber_create = client.post(
        "/api/v1/customer-profiles/",
        headers=auth_header(barber_token),
        json={
            "phone_number": "+27 82 123 4567",
            "address": "Barber address",
        },
    )

    check(
        barber_create.status_code == 403,
        "Barber cannot create a customer profile",
    )

    barber_get = client.get(
        "/api/v1/customer-profiles/me",
        headers=auth_header(barber_token),
    )

    check(
        barber_get.status_code == 403,
        "Barber cannot retrieve a customer profile",
    )

    barber_update = client.patch(
        "/api/v1/customer-profiles/me",
        headers=auth_header(barber_token),
        json={"address": "Unauthorized update"},
    )

    check(
        barber_update.status_code == 403,
        "Barber cannot update a customer profile",
    )

    print(
        "\n========== ALL CUSTOMER PROFILE TESTS PASSED ==========\n"
    )

finally:
    # Delete only the temporary profiles created by this test.
    for profile_id in created_profile_ids:
        profile = db.get(CustomerProfile, profile_id)

        if profile is not None:
            db.delete(profile)

    db.commit()

    # Delete only the temporary user accounts created by this test.
    for user_id in created_user_ids:
        user = db.get(User, user_id)

        if user is not None:
            db.delete(user)

    db.commit()
    db.close()
    client.close()

    print("Temporary profiles and accounts cleaned up.")
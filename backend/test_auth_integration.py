from datetime import timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.security import create_access_token, verify_password
from app.db.session import SessionLocal
from app.main import app
from app.models.user import User


# Generate a unique email so the test does not conflict with existing users.
test_email = f"auth-test-{uuid4().hex}@example.com"
test_password = "SecureTestPassword123!"

client = TestClient(app)
db = SessionLocal()

test_user_id = None


def check(condition: bool, description: str) -> None:
    if not condition:
        raise AssertionError(f"FAILED: {description}")

    print(f"PASSED: {description}")


try:
    print("\n========== AUTHENTICATION INTEGRATION TESTS ==========\n")

    # 1. Register a customer.
    registration_response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Authentication Test User",
            "email": test_email,
            "password": test_password,
            "role": "barber",
            "is_active": False,
        },
    )

    check(
        registration_response.status_code == 201,
        "Customer registration returns HTTP 201",
    )

    registration_data = registration_response.json()

    check(
        registration_data["email"] == test_email,
        "Registration returns the normalized email",
    )

    check(
        registration_data["role"] == "customer",
        "Public registration cannot assign the barber role",
    )

    check(
        registration_data["is_active"] is True,
        "Public registration creates an active account",
    )

    check(
        "hashed_password" not in registration_data
        and "password" not in registration_data,
        "Registration response does not expose password data",
    )

    test_user_id = registration_data["id"]

    # 2. Verify the account and password hash in PostgreSQL.
    stored_user = db.get(User, test_user_id)

    check(
        stored_user is not None,
        "Registered user is stored in PostgreSQL",
    )

    check(
        stored_user.hashed_password != test_password,
        "Stored password is not plain text",
    )

    check(
        verify_password(test_password, stored_user.hashed_password),
        "Stored Argon2 hash verifies the original password",
    )

    check(
        stored_user.role == "customer",
        "Database confirms the user has the customer role",
    )

    # 3. Reject duplicate registration.
    duplicate_response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Duplicate Test User",
            "email": test_email.upper(),
            "password": test_password,
        },
    )

    check(
        duplicate_response.status_code == 409,
        "Duplicate email registration returns HTTP 409",
    )

    # 4. Log in with the correct credentials.
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": test_email,
            "password": test_password,
        },
    )

    check(
        login_response.status_code == 200,
        "Login with correct credentials returns HTTP 200",
    )

    token_data = login_response.json()
    access_token = token_data["access_token"]

    check(
        token_data["token_type"] == "bearer",
        "Login returns bearer token type",
    )

    check(
        isinstance(access_token, str) and len(access_token) > 0,
        "Login returns a JWT access token",
    )

    # 5. Reject an incorrect password.
    wrong_password_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": test_email,
            "password": "WrongPassword123!",
        },
    )

    check(
        wrong_password_response.status_code == 401,
        "Incorrect password returns HTTP 401",
    )

    # 6. Retrieve the authenticated user's details.
    authenticated_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    check(
        authenticated_response.status_code == 200,
        "Authenticated /me request returns HTTP 200",
    )

    current_user_data = authenticated_response.json()

    check(
        current_user_data["id"] == test_user_id,
        "/me returns the correct user",
    )

    check(
        current_user_data["email"] == test_email,
        "/me returns the authenticated user's email",
    )

    check(
        "hashed_password" not in current_user_data,
        "/me does not expose the password hash",
    )

    # 7. Reject missing and invalid tokens.
    missing_token_response = client.get("/api/v1/auth/me")

    check(
        missing_token_response.status_code == 401,
        "Missing bearer token returns HTTP 401",
    )

    invalid_token_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    check(
        invalid_token_response.status_code == 401,
        "Invalid JWT returns HTTP 401",
    )

    # 8. Reject an expired token.
    expired_token = create_access_token(
        subject=test_user_id,
        expires_delta=timedelta(seconds=-1),
    )

    expired_token_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    check(
        expired_token_response.status_code == 401,
        "Expired JWT returns HTTP 401",
    )

    # 9. Reject inactive accounts.
    stored_user.is_active = False
    db.commit()

    inactive_me_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    check(
        inactive_me_response.status_code == 403,
        "Inactive account cannot access /me",
    )

    inactive_login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": test_email,
            "password": test_password,
        },
    )

    check(
        inactive_login_response.status_code == 403,
        "Inactive account cannot log in",
    )

    print("\n========== ALL AUTHENTICATION TESTS PASSED ==========\n")

finally:
    # Remove only the temporary account created by this test.
    if test_user_id is not None:
        user_to_delete = db.get(User, test_user_id)

        if user_to_delete is not None:
            db.delete(user_to_delete)
            db.commit()
            print("Test account cleaned up from PostgreSQL.")

    db.close()
    client.close()
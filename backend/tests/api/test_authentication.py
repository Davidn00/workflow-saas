"""Authentication API tests."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.identity.models import User
from app.modules.identity.security import verify_password


def test_register_user(client, db_session: Session):
    """Registration stores a password hash, never plaintext."""

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "developer@example.com",
            "password": "SecurePassword123!",
            "full_name": "Test Developer",
        },
    )

    assert response.status_code == 201

    user = db_session.scalar(select(User).where(User.email == "developer@example.com"))

    assert user is not None
    assert user.hashed_password != "SecurePassword123!"
    assert verify_password(
        "SecurePassword123!",
        user.hashed_password,
    )


def test_duplicate_registration_is_rejected(client):
    """Normalized duplicate emails cannot be registered twice."""

    payload = {
        "email": "developer@example.com",
        "password": "SecurePassword123!",
        "full_name": "Developer",
    }

    first = client.post("/api/v1/auth/register", json=payload)

    second = client.post(
        "/api/v1/auth/register",
        json={
            **payload,
            "email": " DEVELOPER@example.com ",
        },
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_login_returns_access_and_refresh_tokens(client):
    """Valid credentials create a token pair."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "password": "SecurePassword123!",
            "full_name": "Login User",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["expires_in"] > 0


def test_login_rejects_invalid_password(client):
    """Incorrect credentials must not authenticate a user."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "password": "SecurePassword123!",
            "full_name": "Login User",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "IncorrectPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_protected_profile_requires_authentication(client):
    """Protected endpoints reject anonymous requests."""

    response = client.get("/api/v1/users/me")

    assert response.status_code == 401

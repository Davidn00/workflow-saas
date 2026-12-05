"""Authentication session security tests."""


def test_refresh_token_rotation(client):
    """A successful refresh invalidates the previous token."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@example.com",
            "password": "SecurePassword123!",
            "full_name": "Refresh User",
        },
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "refresh@example.com",
            "password": "SecurePassword123!",
        },
    )

    original_refresh = login.json()["refresh_token"]

    refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_refresh},
    )

    assert refresh.status_code == 200

    rotated_refresh = refresh.json()["refresh_token"]

    assert rotated_refresh != original_refresh

    # Reusing a rotated token must be rejected.
    replay = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_refresh},
    )

    assert replay.status_code == 401

    # The replay detection policy revokes the compromised token family.
    latest_attempt = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated_refresh},
    )

    assert latest_attempt.status_code == 401


def test_logout_revokes_refresh_session(client):
    """Logout invalidates the associated authentication session."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "logout@example.com",
            "password": "SecurePassword123!",
            "full_name": "Logout User",
        },
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "logout@example.com",
            "password": "SecurePassword123!",
        },
    )

    tokens = login.json()

    logout = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert logout.status_code == 204

    profile = client.get(
        "/api/v1/users/me",
        headers={
            "Authorization": f"Bearer {tokens['access_token']}",
        },
    )

    assert profile.status_code == 401

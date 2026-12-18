"""User preferences API tests."""


def test_user_can_update_preferences(client):
    """Users can persist supported locale and theme settings."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "preferences@example.com",
            "password": "SecurePassword123!",
            "full_name": "Preference User",
        },
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "preferences@example.com",
            "password": "SecurePassword123!",
        },
    )

    token = login.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}",
    }

    response = client.patch(
        "/api/v1/users/me/preferences",
        headers=headers,
        json={
            "locale": "es",
            "theme": "dark",
        },
    )

    assert response.status_code == 200
    assert response.json()["locale"] == "es"
    assert response.json()["theme"] == "dark"

    # Verify persistence.
    persisted = client.get(
        "/api/v1/users/me/preferences",
        headers=headers,
    )

    assert persisted.status_code == 200
    assert persisted.json()["locale"] == "es"
    assert persisted.json()["theme"] == "dark"


def test_invalid_theme_is_rejected(client):
    """Unsupported theme values cannot be persisted."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "invalid-theme@example.com",
            "password": "SecurePassword123!",
            "full_name": "Theme User",
        },
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "invalid-theme@example.com",
            "password": "SecurePassword123!",
        },
    )

    response = client.patch(
        "/api/v1/users/me/preferences",
        headers={
            "Authorization": f"Bearer {login.json()['access_token']}",
        },
        json={"theme": "blue"},
    )

    assert response.status_code == 422


def test_default_preferences_are_not_persisted_before_first_choice(client):
    """A new profile can use local guest preferences before synchronization."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "new-preferences@example.com",
            "password": "SecurePassword123!",
            "full_name": "New Preference User",
        },
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "new-preferences@example.com",
            "password": "SecurePassword123!",
        },
    )

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}",
    }

    response = client.get(
        "/api/v1/users/me/preferences",
        headers=headers,
    )

    assert response.status_code == 200

    assert response.json()["is_initialized"] is False

    synchronized = client.patch(
        "/api/v1/users/me/preferences",
        headers=headers,
        json={
            "locale": "es",
            "theme": "dark",
        },
    )

    assert synchronized.status_code == 200

    persisted = client.get(
        "/api/v1/users/me/preferences",
        headers=headers,
    )

    assert persisted.json()["locale"] == "es"
    assert persisted.json()["theme"] == "dark"
    assert persisted.json()["is_initialized"] is True

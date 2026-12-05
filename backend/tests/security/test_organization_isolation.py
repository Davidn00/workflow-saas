"""Integration tests for organization isolation."""


def register_and_login(client, email: str) -> str:
    """Create an account and return its access token."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "SecurePassword123!",
            "full_name": "Test User",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 200

    return response.json()["access_token"]


def create_organization(client, access_token: str, name: str) -> str:
    """Create an organization and return its UUID."""

    response = client.post(
        "/api/v1/organizations",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
        json={"name": name},
    )

    assert response.status_code == 201

    return response.json()["id"]


def test_user_cannot_access_another_organization(client):
    """A user cannot select an organization without membership."""

    token_a = register_and_login(
        client,
        "user-a@example.com",
    )

    token_b = register_and_login(
        client,
        "user-b@example.com",
    )

    organization_a = create_organization(
        client,
        token_a,
        "Company A",
    )

    organization_b = create_organization(
        client,
        token_b,
        "Company B",
    )

    # User A can access their own organization.
    own_response = client.get(
        "/api/v1/organizations/current/members",
        headers={
            "Authorization": f"Bearer {token_a}",
            "X-Organization-ID": organization_a,
        },
    )

    assert own_response.status_code == 200

    # User A cannot select organization B.
    foreign_response = client.get(
        "/api/v1/organizations/current/members",
        headers={
            "Authorization": f"Bearer {token_a}",
            "X-Organization-ID": organization_b,
        },
    )

    assert foreign_response.status_code == 403


def test_anonymous_user_cannot_create_organization(client):
    """Organization creation requires authentication."""

    response = client.post(
        "/api/v1/organizations",
        json={"name": "Unauthorized Company"},
    )

    assert response.status_code == 401

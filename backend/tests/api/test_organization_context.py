"""Tests for organization context and member administration endpoints."""

import uuid

from sqlalchemy import select

from app.modules.authorization.models import Role
from app.modules.identity.models import User
from app.modules.organizations.models import Membership


def create_authenticated_user(client, email: str) -> dict:
    """Register and authenticate a test user."""

    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "SecurePassword123!",
            "full_name": "Organization Test User",
        },
    )

    assert registration.status_code == 201

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 200

    return response.json()


def create_test_organization(client, access_token: str) -> dict:
    """Create an organization using the authenticated user."""

    response = client.post(
        "/api/v1/organizations",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
        json={
            "name": "Test Organization",
        },
    )

    assert response.status_code == 201

    return response.json()


def organization_headers(
    access_token: str,
    organization_id: str,
) -> dict:
    """Build the headers required for tenant-scoped requests."""

    return {
        "Authorization": f"Bearer {access_token}",
        "X-Organization-ID": organization_id,
    }


def test_current_context_returns_effective_permissions(client):
    """An organization owner receives the permissions assigned to OWNER."""

    tokens = create_authenticated_user(
        client,
        "owner-context@example.com",
    )

    organization = create_test_organization(
        client,
        tokens["access_token"],
    )

    response = client.get(
        "/api/v1/organizations/current/context",
        headers=organization_headers(
            tokens["access_token"],
            organization["id"],
        ),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["organization"]["id"] == organization["id"]
    assert body["role_code"] == "OWNER"

    assert "customer:read" in body["permissions"]
    assert "audit:read" in body["permissions"]
    assert "organization:members:invite" in body["permissions"]

    assert body["membership"]["status"] == "ACTIVE"


def test_current_context_rejects_invalid_membership(client):
    """A user cannot select an organization without active membership."""

    tokens = create_authenticated_user(
        client,
        "unauthorized-context@example.com",
    )

    response = client.get(
        "/api/v1/organizations/current/context",
        headers=organization_headers(
            tokens["access_token"],
            str(uuid.uuid4()),
        ),
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == "permission_denied"


def test_members_include_public_user_and_role_information(client):
    """Members expose public profile and role information."""

    tokens = create_authenticated_user(
        client,
        "owner-members@example.com",
    )

    organization = create_test_organization(
        client,
        tokens["access_token"],
    )

    response = client.get(
        "/api/v1/organizations/current/members",
        headers=organization_headers(
            tokens["access_token"],
            organization["id"],
        ),
    )

    assert response.status_code == 200

    members = response.json()

    assert len(members) == 1

    owner = members[0]

    assert owner["user"]["email"] == "owner-members@example.com"
    assert owner["user"]["full_name"] == "Organization Test User"
    assert owner["role"]["code"] == "OWNER"


def test_assignable_roles_exclude_owner(client):
    """Organization invitations cannot assign the OWNER role."""

    tokens = create_authenticated_user(
        client,
        "owner-roles@example.com",
    )

    organization = create_test_organization(
        client,
        tokens["access_token"],
    )

    response = client.get(
        "/api/v1/organizations/current/roles",
        headers=organization_headers(
            tokens["access_token"],
            organization["id"],
        ),
    )

    assert response.status_code == 200

    roles = response.json()

    assert roles

    assert all(role["code"] != "OWNER" for role in roles)


def test_invitation_can_be_listed_and_revoked(client):
    """An owner can list and revoke an organization invitation."""

    tokens = create_authenticated_user(
        client,
        "owner-invitation@example.com",
    )

    organization = create_test_organization(
        client,
        tokens["access_token"],
    )

    headers = organization_headers(
        tokens["access_token"],
        organization["id"],
    )

    roles_response = client.get(
        "/api/v1/organizations/current/roles",
        headers=headers,
    )

    assert roles_response.status_code == 200

    member_role = next(role for role in roles_response.json() if role["code"] == "MEMBER")

    invitation_response = client.post(
        "/api/v1/organizations/current/invitations",
        headers=headers,
        json={
            "email": "new-member@example.com",
            "role_id": member_role["id"],
        },
    )

    assert invitation_response.status_code == 201

    invitation_id = invitation_response.json()["id"]

    list_response = client.get(
        "/api/v1/organizations/current/invitations",
        headers=headers,
    )

    assert list_response.status_code == 200

    assert any(item["id"] == invitation_id for item in list_response.json())

    revoke_response = client.delete(
        f"/api/v1/organizations/current/invitations/{invitation_id}",
        headers=headers,
    )

    assert revoke_response.status_code == 204

    list_after_revoke = client.get(
        "/api/v1/organizations/current/invitations",
        headers=headers,
    )

    assert list_after_revoke.status_code == 200

    assert all(item["id"] != invitation_id for item in list_after_revoke.json())


def test_owner_can_change_active_member_role(client, db_session):
    """An organization owner can assign an allowed system role."""

    owner = create_authenticated_user(
        client,
        "role-owner@example.com",
    )

    organization = create_test_organization(
        client,
        owner["access_token"],
    )

    member_tokens = create_authenticated_user(
        client,
        "role-member@example.com",
    )

    member_user = db_session.scalar(
        select(User).where(
            User.email == "role-member@example.com",
        )
    )

    assert member_user is not None

    member_role = db_session.scalar(
        select(Role).where(
            Role.code == "MEMBER",
            Role.organization_id.is_(None),
            Role.is_system.is_(True),
        )
    )

    admin_role = db_session.scalar(
        select(Role).where(
            Role.code == "ADMIN",
            Role.organization_id.is_(None),
            Role.is_system.is_(True),
        )
    )

    assert member_role is not None
    assert admin_role is not None

    membership = Membership(
        organization_id=uuid.UUID(organization["id"]),
        user_id=member_user.id,
        role_id=member_role.id,
        status="ACTIVE",
    )

    db_session.add(membership)
    db_session.commit()
    db_session.refresh(membership)

    headers = organization_headers(
        owner["access_token"],
        organization["id"],
    )

    response = client.patch(
        f"/api/v1/organizations/current/members/{membership.id}/role",
        headers=headers,
        json={
            "role_id": str(admin_role.id),
        },
    )

    assert response.status_code == 200

    assert response.json()["role_id"] == str(admin_role.id)

    # The new role must be effective for the member's next request.
    context_response = client.get(
        "/api/v1/organizations/current/context",
        headers=organization_headers(
            member_tokens["access_token"],
            organization["id"],
        ),
    )

    assert context_response.status_code == 200
    assert context_response.json()["role_code"] == "ADMIN"

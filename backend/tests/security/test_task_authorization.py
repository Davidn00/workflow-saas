"""Security tests for task assignment and resource authorization."""

import uuid

from sqlalchemy import select

from app.modules.authorization.models import Role
from app.modules.identity.models import User
from app.modules.organizations.models import Membership


def register_user(client, email: str) -> dict:
    """Create a test user and return authentication headers."""

    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "SecurePassword123!",
            "full_name": "Task Security User",
        },
    )

    assert registration.status_code in (201, 409)

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "SecurePassword123!",
        },
    )

    assert login.status_code == 200

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_member_cannot_access_an_unrelated_task(client, db_session):
    """A regular member cannot access tasks owned by other members."""

    owner_login = register_user(client, "task-owner-sec@example.com")

    organization = client.post(
        "/api/v1/organizations",
        headers=owner_login,
        json={"name": "Task Security Workspace"},
    )

    assert organization.status_code == 201

    organization_id = organization.json()["id"]

    owner_headers = {
        **owner_login,
        "X-Organization-ID": organization_id,
    }

    created = client.post(
        "/api/v1/tasks",
        headers=owner_headers,
        json={"title": "Confidential task"},
    )

    assert created.status_code == 201

    task_id = created.json()["id"]

    # Register a second user who is not the creator or assignee.
    member_headers = register_user(
        client,
        "task-member-sec@example.com",
    )

    # Membership setup is deliberately performed through the test database,
    # rather than adding a public endpoint that bypasses invitations.
    member = db_session.scalar(select(User).where(User.email == "task-member-sec@example.com"))

    role = db_session.scalar(
        select(Role).where(
            Role.code == "MEMBER",
            Role.organization_id.is_(None),
        )
    )

    assert member is not None
    assert role is not None

    db_session.add(
        Membership(
            organization_id=uuid.UUID(organization_id),
            user_id=member.id,
            role_id=role.id,
            status="ACTIVE",
        )
    )

    db_session.commit()

    member_headers["X-Organization-ID"] = organization_id

    # Organization membership alone does not grant access to every task.
    response = client.get(
        f"/api/v1/tasks/{task_id}",
        headers=member_headers,
    )

    assert response.status_code == 403


def test_member_cannot_access_team_view(client, db_session):
    """Members must use the personal task view, not the team view."""

    owner_headers = register_user(
        client,
        "task-team-owner-sec@example.com",
    )

    organization = client.post(
        "/api/v1/organizations",
        headers=owner_headers,
        json={"name": "Team Security Workspace"},
    )

    assert organization.status_code == 201

    organization_id = organization.json()["id"]

    member_headers = register_user(
        client,
        "task-team-member-sec@example.com",
    )

    member = db_session.scalar(select(User).where(User.email == "task-team-member-sec@example.com"))

    role = db_session.scalar(
        select(Role).where(
            Role.code == "MEMBER",
            Role.organization_id.is_(None),
        )
    )

    assert member is not None
    assert role is not None

    db_session.add(
        Membership(
            organization_id=uuid.UUID(organization_id),
            user_id=member.id,
            role_id=role.id,
            status="ACTIVE",
        )
    )

    db_session.commit()

    member_headers["X-Organization-ID"] = organization_id

    response = client.get(
        "/api/v1/tasks/team",
        headers=member_headers,
    )

    assert response.status_code == 403

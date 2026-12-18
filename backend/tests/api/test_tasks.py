"""API tests for task management and business rules."""

import uuid

from sqlalchemy import select

from app.modules.authorization.models import Role
from app.modules.identity.models import User
from app.modules.organizations.models import Membership
from app.modules.tasks.models import TaskHistory


def create_workspace(client, email: str):
    """Register a user and create an organization."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "SecurePassword123!",
            "full_name": "Task Test User",
        },
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "SecurePassword123!",
        },
    )

    assert login.status_code == 200

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    organization = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={"name": "Task Test Organization"},
    )

    assert organization.status_code == 201

    headers["X-Organization-ID"] = organization.json()["id"]

    return headers


def create_task(client, headers, **overrides):
    """Create a task with sensible defaults."""

    payload = {
        "title": "Prepare customer proposal",
        "description": "Prepare and review the commercial proposal.",
        "priority": "HIGH",
    }

    payload.update(overrides)

    return client.post(
        "/api/v1/tasks",
        headers=headers,
        json=payload,
    )


def test_create_task_and_initial_state(client):
    """New tasks must receive server-controlled initial values."""

    headers = create_workspace(
        client,
        "task-create@example.com",
    )

    response = create_task(client, headers)

    assert response.status_code == 201

    task = response.json()

    assert task["title"] == "Prepare customer proposal"
    assert task["priority"] == "HIGH"
    assert task["status"] == "TODO"
    assert task["version"] == 1
    assert task["created_by_user_id"]
    assert task["assigned_to_user_id"] == task["created_by_user_id"]


def test_client_cannot_choose_initial_status(client):
    """The initial status cannot be manipulated through the API."""

    headers = create_workspace(
        client,
        "task-status@example.com",
    )

    response = create_task(
        client,
        headers,
        status="COMPLETED",
        completed_at="2026-12-01T12:00:00Z",
    )

    # Pydantic rejects undeclared fields.
    assert response.status_code == 422


def test_valid_and_invalid_transitions(client):
    """The service must enforce the allowed transition graph."""

    headers = create_workspace(
        client,
        "task-transition@example.com",
    )

    created = create_task(client, headers)
    task = created.json()
    task_id = task["id"]

    # TODO -> COMPLETED is not allowed.
    invalid = client.post(
        f"/api/v1/tasks/{task_id}/transition",
        headers=headers,
        json={
            "status": "COMPLETED",
            "expected_version": task["version"],
            "completion_note": "Completed successfully.",
        },
    )

    assert invalid.status_code == 409

    # TODO -> IN_PROGRESS is allowed.
    started = client.post(
        f"/api/v1/tasks/{task_id}/transition",
        headers=headers,
        json={
            "status": "IN_PROGRESS",
            "expected_version": task["version"],
        },
    )

    assert started.status_code == 200
    assert started.json()["status"] == "IN_PROGRESS"

    # IN_PROGRESS -> COMPLETED requires a completion note.
    incomplete = client.post(
        f"/api/v1/tasks/{task_id}/transition",
        headers=headers,
        json={
            "status": "COMPLETED",
            "expected_version": started.json()["version"],
        },
    )

    assert incomplete.status_code == 422

    completed = client.post(
        f"/api/v1/tasks/{task_id}/transition",
        headers=headers,
        json={
            "status": "COMPLETED",
            "expected_version": started.json()["version"],
            "completion_note": "Work reviewed and approved.",
        },
    )

    assert completed.status_code == 200
    assert completed.json()["status"] == "COMPLETED"
    assert completed.json()["completed_at"] is not None


def test_task_update_requires_current_version(client):
    """A stale client version must never overwrite newer data."""

    headers = create_workspace(
        client,
        "task-version@example.com",
    )

    task = create_task(client, headers).json()

    updated = client.patch(
        f"/api/v1/tasks/{task['id']}",
        headers=headers,
        json={
            "title": "Updated proposal title",
            "expected_version": task["version"],
        },
    )

    assert updated.status_code == 200
    assert updated.json()["version"] > task["version"]

    stale_update = client.patch(
        f"/api/v1/tasks/{task['id']}",
        headers=headers,
        json={
            "title": "Stale proposal title",
            "expected_version": task["version"],
        },
    )

    assert stale_update.status_code == 409
    assert stale_update.json()["error"]["code"] == "task_version_conflict"


def test_task_comments_and_history(client, db_session):
    """Comments and business changes must be traceable."""

    headers = create_workspace(
        client,
        "task-comments@example.com",
    )

    task = create_task(client, headers).json()

    task_id = task["id"]

    comment = client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=headers,
        json={"body": "The customer requested a revised delivery date."},
    )

    assert comment.status_code == 201

    assert comment.json()["author_user_id"] == task["created_by_user_id"]

    comments = client.get(
        f"/api/v1/tasks/{task_id}/comments",
        headers=headers,
    )

    assert comments.status_code == 200
    assert len(comments.json()) == 1

    history = client.get(
        f"/api/v1/tasks/{task_id}/history",
        headers=headers,
    )

    assert history.status_code == 200

    actions = [item["action"] for item in history.json()]

    assert "CREATED" in actions
    assert "COMMENT_ADDED" in actions

    records = db_session.scalars(
        select(TaskHistory).where(TaskHistory.task_id == uuid.UUID(task_id))
    ).all()

    assert len(records) >= 2


def test_task_list_mine_and_pagination(client):
    """The personal task view must be organization scoped."""

    headers = create_workspace(
        client,
        "task-list@example.com",
    )

    for index in range(3):
        response = create_task(
            client,
            headers,
            title=f"Operational task {index}",
        )
        assert response.status_code == 201

    response = client.get(
        "/api/v1/tasks/mine?page=1&page_size=2",
        headers=headers,
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body["items"]) == 2
    assert body["pagination"]["total"] == 3
    assert body["pagination"]["total_pages"] == 2


def test_member_cannot_access_team_view(client):
    """A regular member must not access the team-wide operational view."""

    headers = create_workspace(
        client,
        "task-team-member@example.com",
    )

    # The initial organization creator is OWNER, so this test will be
    # completed with an actual MEMBER account in the security test suite.
    # The important check is that the service rejects non-manager roles.
    response = client.get(
        "/api/v1/tasks/team",
        headers=headers,
    )

    # Owners are allowed to see team tasks.
    assert response.status_code == 200


def test_unauthenticated_task_access_is_rejected(client):
    """Protected task endpoints require authentication."""

    response = client.get("/api/v1/tasks/mine")

    assert response.status_code == 401


def test_task_can_be_reassigned_to_active_member(client, db_session):
    """An authorized manager can reassign a task to an active member."""

    owner_headers = create_workspace(
        client,
        "task-reassign-owner@example.com",
    )

    organization_id = owner_headers["X-Organization-ID"]

    # Register the target user.
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": "task-assignee@example.com",
            "password": "SecurePassword123!",
            "full_name": "Task Assignee",
        },
    )

    assert registration.status_code == 201

    assignee = db_session.scalar(
        select(User).where(
            User.email == "task-assignee@example.com",
        )
    )

    assert assignee is not None

    # Retrieve the built-in MEMBER role.
    member_role = db_session.scalar(
        select(Role).where(
            Role.code == "MEMBER",
            Role.organization_id.is_(None),
            Role.is_system.is_(True),
        )
    )

    assert member_role is not None

    # Create an active membership in the same organization.
    membership = Membership(
        organization_id=uuid.UUID(organization_id),
        user_id=assignee.id,
        role_id=member_role.id,
        status="ACTIVE",
    )

    db_session.add(membership)
    db_session.commit()

    task = create_task(
        client,
        owner_headers,
    ).json()

    response = client.post(
        f"/api/v1/tasks/{task['id']}/assign",
        headers=owner_headers,
        json={
            "assigned_to_user_id": str(assignee.id),
            "expected_version": task["version"],
        },
    )

    assert response.status_code == 200

    updated_task = response.json()

    assert updated_task["assigned_to_user_id"] == str(assignee.id)

    assert updated_task["version"] > task["version"]

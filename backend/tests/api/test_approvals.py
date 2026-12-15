"""API tests for approval requests and sequential decisions."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.modules.authorization.models import Role
from app.modules.identity.models import User
from app.modules.organizations.models import Membership


def create_workspace(client, email):
    """Create an authenticated user and organization."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "SecurePassword123!",
            "full_name": "Approval Test User",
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
        json={"name": "Approval Test Organization"},
    )

    assert organization.status_code == 201

    headers["X-Organization-ID"] = organization.json()["id"]

    return headers


def get_owner_id(client, headers):
    """Retrieve the owner user ID."""

    response = client.get(
        "/api/v1/organizations/current/members",
        headers=headers,
    )

    assert response.status_code == 200

    return response.json()[0]["user_id"]


def create_member(
    client,
    db_session,
    organization_id,
    email,
):
    """Create an authenticated user with an active MEMBER membership."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "SecurePassword123!",
            "full_name": "Approval Member",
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

    user = db_session.scalar(select(User).where(User.email == email))

    role = db_session.scalar(
        select(Role).where(
            Role.code == "MEMBER",
            Role.organization_id.is_(None),
            Role.is_system.is_(True),
        )
    )

    assert user is not None
    assert role is not None

    db_session.add(
        Membership(
            organization_id=uuid.UUID(str(organization_id)),
            user_id=user.id,
            role_id=role.id,
            status="ACTIVE",
        )
    )

    db_session.commit()

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}",
        "X-Organization-ID": str(organization_id),
    }

    return headers, user.id


def create_published_workflow(
    client,
    headers,
    approver_id,
):
    """Create and publish a workflow with two sequential steps."""

    created = client.post(
        "/api/v1/workflows",
        headers=headers,
        json={
            "name": "Purchase Approval",
            "definition": {
                "steps": [
                    {
                        "name": "Manager Review",
                        "approver_user_id": str(approver_id),
                    },
                    {
                        "name": "Director Review",
                        "approver_user_id": str(approver_id),
                    },
                ]
            },
        },
    )

    assert created.status_code == 201

    published = client.post(
        f"/api/v1/workflows/{created.json()['id']}/publish",
        headers=headers,
    )

    assert published.status_code == 201

    return published.json()


def create_request(
    client,
    headers,
    workflow_version_id,
    **overrides,
):
    """Create an approval request with standard test data."""

    payload = {
        "workflow_version_id": workflow_version_id,
        "title": "Purchase new equipment",
        "description": "Purchase request for engineering.",
        "payload": {"amount": 2500},
    }

    payload.update(overrides)

    return client.post(
        "/api/v1/approvals",
        headers=headers,
        json=payload,
    )


def test_create_approval_request(client):
    """A request must instantiate its published workflow steps."""

    headers = create_workspace(
        client,
        "approval-create@example.com",
    )

    approver_id = get_owner_id(client, headers)

    version = create_published_workflow(
        client,
        headers,
        approver_id,
    )

    response = create_request(
        client,
        headers,
        version["id"],
    )

    assert response.status_code == 201, response.text

    request = response.json()

    assert request["status"] == "PENDING"
    assert request["workflow_version_id"] == version["id"]
    assert len(request["steps"]) == 2

    assert request["steps"][0]["status"] == "PENDING"
    assert request["steps"][1]["status"] == "PENDING"

    assert request["steps"][0]["activated_at"] is not None
    assert request["steps"][1]["activated_at"] is None


def test_approval_requires_sequential_decisions(client):
    """A later step cannot execute before the current step is approved."""

    headers = create_workspace(
        client,
        "approval-sequential@example.com",
    )

    approver_id = get_owner_id(client, headers)

    version = create_published_workflow(
        client,
        headers,
        approver_id,
    )

    request = create_request(
        client,
        headers,
        version["id"],
    ).json()

    first = client.post(
        f"/api/v1/approvals/{request['id']}/decision",
        headers=headers,
        json={
            "decision": "APPROVED",
            "comment": "First review completed.",
            "expected_version": request["version"],
        },
    )

    assert first.status_code == 200

    first_result = first.json()

    assert first_result["status"] == "PENDING"
    assert first_result["current_step_index"] == 1

    assert first_result["steps"][0]["status"] == "APPROVED"
    assert first_result["steps"][1]["activated_at"] is not None

    second = client.post(
        f"/api/v1/approvals/{request['id']}/decision",
        headers=headers,
        json={
            "decision": "APPROVED",
            "comment": "Final review completed.",
            "expected_version": first_result["version"],
        },
    )

    assert second.status_code == 200

    result = second.json()

    assert result["status"] == "APPROVED"
    assert len(result["decisions"]) == 2


def test_rejected_approval_is_terminal(client):
    """Rejection terminates the request and skips remaining steps."""

    headers = create_workspace(
        client,
        "approval-reject@example.com",
    )

    approver_id = get_owner_id(client, headers)

    version = create_published_workflow(
        client,
        headers,
        approver_id,
    )

    request = create_request(
        client,
        headers,
        version["id"],
    ).json()

    response = client.post(
        f"/api/v1/approvals/{request['id']}/decision",
        headers=headers,
        json={
            "decision": "REJECTED",
            "comment": "The purchase does not meet requirements.",
            "expected_version": request["version"],
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "REJECTED"
    assert result["steps"][0]["status"] == "REJECTED"
    assert result["steps"][1]["status"] == "SKIPPED"


def test_duplicate_approval_decision_is_rejected(client):
    """A processed decision cannot be repeated with a stale version."""

    headers = create_workspace(
        client,
        "approval-duplicate@example.com",
    )

    approver_id = get_owner_id(client, headers)

    version = create_published_workflow(
        client,
        headers,
        approver_id,
    )

    request = create_request(
        client,
        headers,
        version["id"],
    ).json()

    payload = {
        "decision": "APPROVED",
        "expected_version": request["version"],
    }

    first = client.post(
        f"/api/v1/approvals/{request['id']}/decision",
        headers=headers,
        json=payload,
    )

    assert first.status_code == 200

    duplicate = client.post(
        f"/api/v1/approvals/{request['id']}/decision",
        headers=headers,
        json=payload,
    )

    assert duplicate.status_code == 409


def test_only_assigned_approver_can_decide(client, db_session):
    """General approval permission does not replace assignment."""

    owner_headers = create_workspace(
        client,
        "approval-owner@example.com",
    )

    organization_id = owner_headers["X-Organization-ID"]

    member_headers, member_id = create_member(
        client,
        db_session,
        organization_id,
        "approval-member@example.com",
    )

    version = create_published_workflow(
        client,
        owner_headers,
        member_id,
    )

    request = create_request(
        client,
        owner_headers,
        version["id"],
    ).json()

    # The organization owner is not the assigned approver.
    denied = client.post(
        f"/api/v1/approvals/{request['id']}/decision",
        headers=owner_headers,
        json={
            "decision": "APPROVED",
            "expected_version": request["version"],
        },
    )

    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "approval_not_assigned"

    # The assigned member can decide.
    allowed = client.post(
        f"/api/v1/approvals/{request['id']}/decision",
        headers=member_headers,
        json={
            "decision": "APPROVED",
            "expected_version": request["version"],
            "comment": "Reviewed by assigned approver.",
        },
    )

    assert allowed.status_code == 200


def test_false_condition_skips_approval_step(client):
    """A condition that evaluates false must skip its step."""

    headers = create_workspace(
        client,
        "approval-condition@example.com",
    )

    approver_id = get_owner_id(client, headers)

    created = client.post(
        "/api/v1/workflows",
        headers=headers,
        json={
            "name": "Conditional Approval",
            "definition": {
                "steps": [
                    {
                        "name": "High Value Review",
                        "approver_user_id": approver_id,
                        "condition": {
                            "field": "amount",
                            "operator": "gte",
                            "value": 1000,
                        },
                    },
                    {
                        "name": "General Review",
                        "approver_user_id": approver_id,
                    },
                ]
            },
        },
    )

    assert created.status_code == 201

    published = client.post(
        f"/api/v1/workflows/{created.json()['id']}/publish",
        headers=headers,
    )

    assert published.status_code == 201

    request = create_request(
        client,
        headers,
        published.json()["id"],
        payload={"amount": 100},
    )

    assert request.status_code == 201

    result = request.json()

    assert result["steps"][0]["status"] == "SKIPPED"
    assert result["steps"][1]["status"] == "PENDING"
    assert result["current_step_index"] == 1


def test_expired_approval_is_cancelled(client, db_session):
    """Expired requests cannot receive approval decisions."""

    headers = create_workspace(
        client,
        "approval-expiration@example.com",
    )

    approver_id = get_owner_id(client, headers)

    version = create_published_workflow(
        client,
        headers,
        approver_id,
    )

    request = create_request(
        client,
        headers,
        version["id"],
        expires_at=(datetime.now(UTC) + timedelta(hours=1)).isoformat(),
    ).json()

    from app.modules.workflows.models import ApprovalRequest

    record = db_session.get(
        ApprovalRequest,
        uuid.UUID(request["id"]),
    )

    assert record is not None

    record.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.commit()

    response = client.post(
        f"/api/v1/approvals/{request['id']}/decision",
        headers=headers,
        json={
            "decision": "APPROVED",
            "expected_version": request["version"],
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "approval_expired"

    db_session.refresh(record)

    assert record.status == "CANCELLED"
    assert record.cancellation_reason == "Expired"


def test_approval_cancellation(client):
    """A requester can cancel their own pending request."""

    headers = create_workspace(
        client,
        "approval-cancel@example.com",
    )

    approver_id = get_owner_id(client, headers)

    version = create_published_workflow(
        client,
        headers,
        approver_id,
    )

    request = create_request(
        client,
        headers,
        version["id"],
    ).json()

    response = client.post(
        f"/api/v1/approvals/{request['id']}/cancel",
        headers=headers,
        json={
            "reason": "The purchase is no longer required.",
            "expected_version": request["version"],
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_foreign_workflow_version_is_rejected(client):
    """An organization cannot create requests from foreign versions."""

    first_headers = create_workspace(
        client,
        "approval-tenant-a@example.com",
    )

    second_headers = create_workspace(
        client,
        "approval-tenant-b@example.com",
    )

    approver_id = get_owner_id(client, first_headers)

    version = create_published_workflow(
        client,
        first_headers,
        approver_id,
    )

    response = create_request(
        client,
        second_headers,
        version["id"],
    )

    assert response.status_code == 404

"""API tests for workflow definitions and publication."""

import uuid


def create_workspace(client, email):
    """Create an authenticated user and organization."""

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "SecurePassword123!",
            "full_name": "Workflow Test User",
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
        json={"name": "Workflow Test Organization"},
    )

    assert organization.status_code == 201

    headers["X-Organization-ID"] = organization.json()["id"]

    return headers


def get_owner_id(client, headers):
    """Resolve the current organization's owner membership."""

    response = client.get(
        "/api/v1/organizations/current/members",
        headers=headers,
    )

    assert response.status_code == 200

    return response.json()[0]["user_id"]


def create_workflow(client, headers, approver_id):
    """Create a valid workflow draft."""

    return client.post(
        "/api/v1/workflows",
        headers=headers,
        json={
            "name": "Expense Approval",
            "description": "Approval process for expenses.",
            "definition": {
                "steps": [
                    {
                        "name": "Manager Review",
                        "approver_user_id": approver_id,
                    }
                ]
            },
        },
    )


def test_workflow_requires_existing_active_approver(client):
    """Reject nonexistent approvers."""

    headers = create_workspace(
        client,
        "workflow-invalid@example.com",
    )

    response = create_workflow(
        client,
        headers,
        str(uuid.uuid4()),
    )

    assert response.status_code == 422


def test_create_and_publish_workflow(client):
    """A valid workflow must be publishable."""

    headers = create_workspace(
        client,
        "workflow-publish@example.com",
    )

    approver_id = get_owner_id(client, headers)

    created = create_workflow(
        client,
        headers,
        approver_id,
    )

    assert created.status_code == 201

    workflow = created.json()

    assert workflow["status"] == "DRAFT"
    assert workflow["version"] == 1

    published = client.post(
        f"/api/v1/workflows/{workflow['id']}/publish",
        headers=headers,
    )

    assert published.status_code == 201

    version = published.json()

    assert version["version_number"] == 1
    assert version["workflow_id"] == workflow["id"]


def test_published_workflow_cannot_be_modified(client):
    """Published definitions must not be directly editable."""

    headers = create_workspace(
        client,
        "workflow-immutable@example.com",
    )

    approver_id = get_owner_id(client, headers)

    created = create_workflow(
        client,
        headers,
        approver_id,
    )

    workflow = created.json()

    published = client.post(
        f"/api/v1/workflows/{workflow['id']}/publish",
        headers=headers,
    )

    assert published.status_code == 201

    updated = client.patch(
        f"/api/v1/workflows/{workflow['id']}",
        headers=headers,
        json={
            "name": "Modified Workflow",
            "expected_version": workflow["version"],
        },
    )

    assert updated.status_code == 409
    assert updated.json()["error"]["code"] == "workflow_not_editable"


def test_workflow_revision_preserves_previous_publication(client):
    """Starting a new revision must preserve the previous snapshot."""

    headers = create_workspace(
        client,
        "workflow-revision@example.com",
    )

    approver_id = get_owner_id(client, headers)

    created = create_workflow(
        client,
        headers,
        approver_id,
    )

    workflow_id = created.json()["id"]

    first = client.post(
        f"/api/v1/workflows/{workflow_id}/publish",
        headers=headers,
    )

    assert first.status_code == 201

    revision = client.post(
        f"/api/v1/workflows/{workflow_id}/revisions",
        headers=headers,
    )

    assert revision.status_code == 200
    assert revision.json()["status"] == "DRAFT"

    versions = client.get(
        f"/api/v1/workflows/{workflow_id}/versions",
        headers=headers,
    )

    assert versions.status_code == 200
    assert len(versions.json()) == 1
    assert versions.json()[0]["version_number"] == 1


def test_workflow_tenant_isolation(client):
    """A foreign organization cannot retrieve another tenant's workflow."""

    first_headers = create_workspace(
        client,
        "workflow-tenant-a@example.com",
    )

    second_headers = create_workspace(
        client,
        "workflow-tenant-b@example.com",
    )

    first_approver = get_owner_id(client, first_headers)

    created = create_workflow(
        client,
        first_headers,
        first_approver,
    )

    assert created.status_code == 201

    workflow_id = created.json()["id"]

    foreign = client.get(
        f"/api/v1/workflows/{workflow_id}",
        headers=second_headers,
    )

    assert foreign.status_code == 404

    foreign_version = client.get(
        f"/api/v1/workflows/{workflow_id}/versions",
        headers=second_headers,
    )

    assert foreign_version.status_code == 404

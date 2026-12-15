"""API tests for organization audit queries."""

from tests.api.test_workflows import (
    create_workflow,
    create_workspace,
    get_owner_id,
)


def test_workflow_publication_creates_audit_events(client):
    """Publishing a workflow must create audit events."""

    headers = create_workspace(
        client,
        "audit-publication@example.com",
    )

    approver_id = get_owner_id(client, headers)

    created = create_workflow(
        client,
        headers,
        approver_id,
    )

    assert created.status_code == 201

    workflow_id = created.json()["id"]

    published = client.post(
        f"/api/v1/workflows/{workflow_id}/publish",
        headers=headers,
    )

    assert published.status_code == 201

    response = client.get(
        "/api/v1/audit/events",
        headers=headers,
        params={
            "resource_type": "workflow",
            "resource_id": workflow_id,
        },
    )

    assert response.status_code == 200

    events = response.json()["items"]

    actions = [event["action"] for event in events]

    assert "WORKFLOW_CREATED" in actions
    assert "WORKFLOW_VERSION_PUBLISHED" in actions

    for event in events:
        assert event["organization_id"] == headers["X-Organization-ID"]
        assert event["actor_user_id"] == approver_id


def test_audit_filter_by_action(client):
    """Audit queries must support action filtering."""

    headers = create_workspace(
        client,
        "audit-filter@example.com",
    )

    approver_id = get_owner_id(client, headers)

    workflow = create_workflow(
        client,
        headers,
        approver_id,
    )

    client.post(
        f"/api/v1/workflows/{workflow.json()['id']}/publish",
        headers=headers,
    )

    response = client.get(
        "/api/v1/audit/events",
        headers=headers,
        params={"action": "WORKFLOW_CREATED"},
    )

    assert response.status_code == 200

    assert all(item["action"] == "WORKFLOW_CREATED" for item in response.json()["items"])


def test_audit_tenant_isolation(client):
    """An organization cannot retrieve another tenant's audit events."""

    first_headers = create_workspace(
        client,
        "audit-tenant-a@example.com",
    )

    second_headers = create_workspace(
        client,
        "audit-tenant-b@example.com",
    )

    approver_id = get_owner_id(client, first_headers)

    workflow = create_workflow(
        client,
        first_headers,
        approver_id,
    )

    client.post(
        f"/api/v1/workflows/{workflow.json()['id']}/publish",
        headers=first_headers,
    )

    response = client.get(
        "/api/v1/audit/events",
        headers=second_headers,
        params={"action": "WORKFLOW_CREATED"},
    )

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_audit_filter_by_actor(client):
    """Audit events must be filterable by actor."""

    headers = create_workspace(
        client,
        "audit-actor@example.com",
    )

    actor_id = get_owner_id(client, headers)

    workflow = create_workflow(
        client,
        headers,
        actor_id,
    )

    client.post(
        f"/api/v1/workflows/{workflow.json()['id']}/publish",
        headers=headers,
    )

    response = client.get(
        "/api/v1/audit/events",
        headers=headers,
        params={"actor_user_id": actor_id},
    )

    assert response.status_code == 200

    assert all(event["actor_user_id"] == actor_id for event in response.json()["items"])

"""PostgreSQL integration tests for immutable historical records."""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError

from app.modules.audit.models import AuditEvent
from app.modules.workflows.models import WorkflowVersion


def test_audit_event_cannot_be_updated(
    db_session,
    client,
):
    """PostgreSQL must reject modifications to audit events."""

    if db_session.get_bind().dialect.name != "postgresql":
        pytest.skip("This test requires PostgreSQL triggers.")

    from tests.api.test_workflows import (
        create_workflow,
        create_workspace,
        get_owner_id,
    )

    headers = create_workspace(
        client,
        "audit-immutable@example.com",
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

    event = db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.organization_id == headers["X-Organization-ID"],
        )
    )

    assert event is not None

    event.action = "TAMPERED"

    with pytest.raises(DBAPIError):
        db_session.commit()

    db_session.rollback()


def test_published_version_cannot_be_modified(
    db_session,
    client,
):
    """Published workflow versions must reject direct SQL updates."""

    if db_session.get_bind().dialect.name != "postgresql":
        pytest.skip("This test requires PostgreSQL triggers.")

    from tests.api.test_workflows import (
        create_workflow,
        create_workspace,
        get_owner_id,
    )

    headers = create_workspace(
        client,
        "workflow-version-immutable@example.com",
    )

    approver_id = get_owner_id(client, headers)

    workflow = create_workflow(
        client,
        headers,
        approver_id,
    )

    published = client.post(
        f"/api/v1/workflows/{workflow.json()['id']}/publish",
        headers=headers,
    )

    version = db_session.get(
        WorkflowVersion,
        published.json()["id"],
    )

    assert version is not None

    version.version_number = 999

    with pytest.raises(DBAPIError):
        db_session.commit()

    db_session.rollback()


def test_audit_event_cannot_be_deleted(
    db_session,
    client,
):
    """PostgreSQL must reject deletion of historical events."""

    if db_session.get_bind().dialect.name != "postgresql":
        pytest.skip("This test requires PostgreSQL triggers.")

    from sqlalchemy import select

    from app.modules.audit.models import AuditEvent
    from tests.api.test_workflows import (
        create_workflow,
        create_workspace,
        get_owner_id,
    )

    headers = create_workspace(
        client,
        "audit-delete@example.com",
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

    event = db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.organization_id == headers["X-Organization-ID"],
        )
    )

    assert event is not None

    db_session.delete(event)

    with pytest.raises(DBAPIError):
        db_session.commit()

    db_session.rollback()

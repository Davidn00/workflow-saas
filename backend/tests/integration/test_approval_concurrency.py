"""Integration tests for approval optimistic concurrency."""

import uuid

import pytest
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.orm.exc import StaleDataError

from app.modules.workflows.models import ApprovalRequest


def test_concurrent_approval_updates_reject_stale_version(
    client,
    db_session,
):
    """Two sessions cannot overwrite the same approval request version."""

    from tests.api.test_approvals import (
        create_published_workflow,
        create_request,
        create_workspace,
        get_owner_id,
    )

    headers = create_workspace(
        client,
        "approval-concurrency@example.com",
    )

    approver_id = get_owner_id(client, headers)

    published = create_published_workflow(
        client,
        headers,
        approver_id,
    )

    created = create_request(
        client,
        headers,
        published["id"],
    )

    assert created.status_code == 201

    request_id = uuid.UUID(created.json()["id"])

    TestingSession = sessionmaker(
        bind=db_session.get_bind(),
        class_=Session,
        autoflush=False,
        expire_on_commit=False,
    )

    first_session = TestingSession()
    second_session = TestingSession()

    try:
        first = first_session.get(
            ApprovalRequest,
            request_id,
        )

        second = second_session.get(
            ApprovalRequest,
            request_id,
        )

        assert first is not None
        assert second is not None

        assert first.version == second.version

        # First transaction changes the request.
        first.description = "Updated by transaction one"
        first_session.commit()

        # Second transaction still has the original version.
        second.description = "Updated by transaction two"

        with pytest.raises(StaleDataError):
            second_session.commit()

        second_session.rollback()

    finally:
        first_session.close()
        second_session.close()

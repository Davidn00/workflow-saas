"""Tests for transactional outbox behavior."""

import pytest

from app.modules.outbox.models import OutboxEvent
from app.modules.outbox.service import OutboxService


def test_duplicate_outbox_event_is_not_created(db_session):
    """The same logical event must not be inserted twice."""

    service = OutboxService(db_session)

    first = service.enqueue(
        event_type="EMAIL_REQUESTED",
        deduplication_key="test-event-001",
        payload={"delivery_id": "test-delivery"},
    )

    db_session.flush()

    second = service.enqueue(
        event_type="EMAIL_REQUESTED",
        deduplication_key="test-event-001",
        payload={"delivery_id": "test-delivery"},
    )

    assert first.id == second.id

    records = db_session.query(OutboxEvent).filter_by(deduplication_key="test-event-001").all()

    assert len(records) == 1


def test_duplicate_key_with_different_payload_fails(db_session):
    """A key cannot represent two different logical events."""

    service = OutboxService(db_session)

    service.enqueue(
        event_type="EMAIL_REQUESTED",
        deduplication_key="test-event-002",
        payload={"delivery_id": "first"},
    )

    db_session.flush()

    with pytest.raises(ValueError):
        service.enqueue(
            event_type="EMAIL_REQUESTED",
            deduplication_key="test-event-002",
            payload={"delivery_id": "different"},
        )

"""Transactional outbox application service."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.outbox.models import OutboxEvent


class OutboxService:
    """Append events to the transaction owned by the caller."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def enqueue(
        self,
        *,
        event_type: str,
        deduplication_key: str,
        payload: dict[str, Any],
        organization_id: uuid.UUID | None = None,
    ) -> OutboxEvent:
        """Register an event without publishing it immediately."""

        existing = self.db.scalar(
            select(OutboxEvent).where(
                OutboxEvent.deduplication_key == deduplication_key,
            )
        )

        if existing is not None:
            # A duplicate key must represent the same logical event.
            if existing.event_type != event_type or existing.payload != payload:
                raise ValueError("Outbox idempotency key conflict.")

            return existing

        event = OutboxEvent(
            organization_id=organization_id,
            event_type=event_type,
            deduplication_key=deduplication_key,
            payload=payload,
            status="PENDING",
            attempts=0,
            max_attempts=10,
        )

        self.db.add(event)

        # Do not commit here. The business service owns the transaction.
        return event

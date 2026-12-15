"""Application services for immutable organization audit events."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.modules.audit.models import AuditEvent

# Sensitive keys that must never be persisted in audit metadata.
SENSITIVE_KEYS = {
    "password",
    "hashedpassword",
    "token",
    "accesstoken",
    "refreshtoken",
    "authorization",
    "cookie",
    "secret",
    "apikey",
    "credential",
    "clientsecret",
}


def sanitize_metadata(
    value: Any,
    *,
    depth: int = 0,
) -> Any:
    """Convert metadata to safe JSON-compatible values."""

    # Prevent excessively nested audit payloads.
    if depth >= 8:
        return "[MAX_DEPTH]"

    if value is None or isinstance(value, (bool, int, float)):
        return value

    if isinstance(value, str):
        return value[:2000]

    if isinstance(value, (uuid.UUID, datetime)):
        return value.isoformat() if isinstance(value, datetime) else str(value)

    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}

        for key, item in list(value.items())[:100]:
            normalized_key = str(key).lower().replace("_", "").replace("-", "")

            # Reject sensitive keys even when they use suffixes such
            # as password_hash, access_token_hash or client_secret.
            sensitive_fragments = (
                "password",
                "token",
                "secret",
                "authorization",
                "cookie",
                "credential",
                "apikey",
            )

            is_sensitive = any(fragment in normalized_key for fragment in sensitive_fragments)

            # A sensitive key holding a container (e.g. "credentials": {...})
            # is traversed so its own secrets are removed individually.
            # A sensitive key holding a plain value is dropped entirely.
            if is_sensitive and not isinstance(item, (dict, list, tuple)):
                continue

            sanitized[str(key)[:100]] = sanitize_metadata(
                item,
                depth=depth + 1,
            )

        return sanitized

    if isinstance(value, (list, tuple)):
        return [sanitize_metadata(item, depth=depth + 1) for item in value[:100]]

    # Do not serialize arbitrary objects or their internal attributes.
    return "[UNSUPPORTED_VALUE]"


class AuditService:
    """Read and append audit events without exposing mutation operations."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id

    def record(
        self,
        *,
        actor_user_id: uuid.UUID | None,
        action: str,
        resource_type: str,
        resource_id: uuid.UUID,
        outcome: str = "SUCCESS",
        metadata: dict[str, Any] | None = None,
        correlation_id: uuid.UUID | None = None,
    ) -> AuditEvent:
        """Append a sanitized event to the current database transaction."""

        if outcome not in {"SUCCESS", "FAILURE"}:
            raise ApplicationError("validation_error", 422)

        if actor_user_id is None and outcome != "SUCCESS":
            # System-generated failure events need an explicit actor
            # or a separate security event mechanism.
            raise ApplicationError("validation_error", 422)

        event = AuditEvent(
            organization_id=self.organization_id,
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome=outcome,
            event_metadata=(sanitize_metadata(metadata) if metadata is not None else None),
            correlation_id=correlation_id,
        )

        self.db.add(event)

        # The caller owns the transaction and commits the event
        # together with the business operation.
        return event

    def list_events(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        actor_user_id: uuid.UUID | None = None,
        resource_type: str | None = None,
        resource_id: uuid.UUID | None = None,
        action: str | None = None,
        outcome: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> dict[str, Any]:
        """Query audit events using mandatory organization isolation."""

        if date_from and date_to and date_from > date_to:
            raise ApplicationError("validation_error", 422)

        statement = select(AuditEvent).where(
            AuditEvent.organization_id == self.organization_id,
        )

        # Optional filters are always combined with the tenant predicate.
        if actor_user_id is not None:
            statement = statement.where(
                AuditEvent.actor_user_id == actor_user_id,
            )

        if resource_type is not None:
            statement = statement.where(
                AuditEvent.resource_type == resource_type,
            )

        if resource_id is not None:
            statement = statement.where(
                AuditEvent.resource_id == resource_id,
            )

        if action is not None:
            statement = statement.where(
                AuditEvent.action == action,
            )

        if outcome is not None:
            statement = statement.where(
                AuditEvent.outcome == outcome,
            )

        if date_from is not None:
            statement = statement.where(
                AuditEvent.created_at >= date_from,
            )

        if date_to is not None:
            statement = statement.where(
                AuditEvent.created_at <= date_to,
            )

        total_statement = select(func.count()).select_from(statement.order_by(None).subquery())

        total = self.db.scalar(total_statement) or 0

        records = self.db.scalars(
            statement.order_by(
                AuditEvent.created_at.desc(),
                AuditEvent.id.desc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()

        return {
            "items": list(records),
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": ((total + page_size - 1) // page_size if total else 0),
            },
        }

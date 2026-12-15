"""Pydantic contracts for audit event queries and responses."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class AuditEventResponse(BaseModel):
    """Public representation of an immutable audit event."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action: str
    resource_type: str
    resource_id: uuid.UUID
    outcome: Literal["SUCCESS", "FAILURE"]
    metadata: dict[str, Any] | None = Field(
        default=None,
        validation_alias="event_metadata",  # <- nombre real en el modelo
        serialization_alias="metadata",  # el JSON de salida sigue diciendo "metadata"
    )
    correlation_id: uuid.UUID | None
    created_at: datetime


class AuditPagination(BaseModel):
    """Standard pagination metadata."""

    page: int
    page_size: int
    total: int
    total_pages: int


class AuditEventPage(BaseModel):
    """Paginated audit event response."""

    items: list[AuditEventResponse]
    pagination: AuditPagination

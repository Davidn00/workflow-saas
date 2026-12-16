"""Public schemas for background job operations."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class BackgroundJobResponse(BaseModel):
    """Safe representation of a background job."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_type: str
    status: Literal[
        "QUEUED",
        "RUNNING",
        "SUCCEEDED",
        "FAILED",
        "CANCELLED",
    ]

    attempts: int
    max_attempts: int

    result: dict[str, Any] | None
    error_code: str | None
    error_message: str | None

    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class BackgroundJobCreate(BaseModel):
    """Validated input for supported background operations."""

    job_type: Literal["EXPORT_TASKS"]

    # Do not accept organization_id or actor_user_id from the body.
    payload: dict[str, Any] = Field(default_factory=dict)

    idempotency_key: str = Field(
        min_length=16,
        max_length=150,
    )

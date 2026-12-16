"""Schemas for asynchronous exports."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ExportRequest(BaseModel):
    """Validated export request."""

    format: Literal["csv", "xlsx"] = "csv"

    # Filters are deliberately allowlisted.
    status: (
        Literal[
            "TODO",
            "IN_PROGRESS",
            "BLOCKED",
            "COMPLETED",
            "CANCELLED",
        ]
        | None
    ) = None


class ExportResponse(BaseModel):
    """Export metadata without exposing internal filesystem paths."""

    id: uuid.UUID
    job_id: uuid.UUID
    file_name: str
    format: str
    status: str
    created_at: datetime
    expires_at: datetime


class ExportDownloadResponse(BaseModel):
    """Public download metadata."""

    export_id: uuid.UUID
    download_endpoint: str
    expires_at: datetime

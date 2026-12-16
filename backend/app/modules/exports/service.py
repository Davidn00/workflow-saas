"""Export file generation and secure storage."""

import csv
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from openpyxl import Workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.exports.models import ExportArtifact
from app.modules.jobs.models import BackgroundJob
from app.modules.tasks.models import Task

settings = get_settings()


def utc_now() -> datetime:
    """Return current UTC time."""
    return datetime.now(UTC)


def get_export_directory() -> Path:
    """Resolve and create the configured private storage directory."""

    directory = Path(settings.export_directory).resolve()

    directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    return directory


def create_task_export(
    db: Session,
    job: BackgroundJob,
) -> ExportArtifact:
    """Generate an organization-scoped task export."""

    if job.organization_id is None:
        raise ValueError("Task exports require an organization.")

    export_id = uuid.uuid4()

    export_directory = get_export_directory()

    export_format = job.payload.get("format", "csv")

    if export_format not in {"csv", "xlsx"}:
        raise ValueError("Unsupported export format.")

    # Never use a user-supplied filename or filesystem path.
    file_name = f"tasks-{export_id}.{export_format}"

    file_path = (export_directory / file_name).resolve()

    # Defense in depth: the final path must remain inside private storage.
    if export_directory not in file_path.parents:
        raise ValueError("Invalid export destination.")

    statement = select(Task).where(
        Task.organization_id == job.organization_id,
    )

    task_status = job.payload.get("status")

    if task_status is not None:
        statement = statement.where(Task.status == task_status)

    # Use a stable ordering for deterministic exports.
    statement = statement.order_by(Task.created_at, Task.id)

    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0

    if total > settings.export_max_rows:
        raise ValueError("Export row limit exceeded.")

    headers = [
        "id",
        "title",
        "description",
        "status",
        "priority",
        "assigned_to_user_id",
        "created_by_user_id",
        "due_at",
        "created_at",
    ]

    # Retrieve rows in bounded batches.
    rows = db.scalars(statement.execution_options(yield_per=settings.export_batch_size))

    if export_format == "csv":
        with file_path.open(
            "w",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            writer = csv.writer(file)
            writer.writerow(headers)

            for task in rows:
                writer.writerow(
                    [
                        str(task.id),
                        task.title,
                        task.description or "",
                        task.status,
                        task.priority,
                        str(task.assigned_to_user_id),
                        str(task.created_by_user_id),
                        task.due_at.isoformat() if task.due_at else "",
                        task.created_at.isoformat(),
                    ]
                )

    else:
        workbook = Workbook(write_only=True)
        worksheet = workbook.create_sheet("Tasks")

        worksheet.append(headers)

        for task in rows:
            worksheet.append(
                [
                    str(task.id),
                    task.title,
                    task.description or "",
                    task.status,
                    task.priority,
                    str(task.assigned_to_user_id),
                    str(task.created_by_user_id),
                    task.due_at.isoformat() if task.due_at else "",
                    task.created_at.isoformat(),
                ]
            )

        workbook.save(file_path)

    artifact = ExportArtifact(
        id=export_id,
        organization_id=job.organization_id,
        job_id=job.id,
        requested_by_user_id=job.actor_user_id,
        file_name=file_name,
        storage_path=str(file_path),
        format=export_format,
        status="READY",
        expires_at=utc_now() + timedelta(hours=settings.export_expiration_hours),
    )

    db.add(artifact)

    return artifact

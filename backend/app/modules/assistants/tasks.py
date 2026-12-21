"""Asynchronous AI indexing tasks."""

import uuid
from typing import Any

from celery import shared_task
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import SessionLocal
from app.modules.assistants.rag.indexing_service import (
    KnowledgeIndexingService,
)


@shared_task(
    bind=True,
    name="app.modules.assistants.tasks.index_knowledge_source",
    queue="ai",
    max_retries=3,
)
def index_knowledge_source(
    # Con bind=True Celery inyecta la instancia de la tarea como "self".
    # Se anota como Any porque, según la versión de los stubs de Celery,
    # Task puede exigir argumentos genéricos y provocaría otro error.
    self: Any,
    organization_id: str,
    source_type: str,
    source_id: str,
) -> bool:
    """Index one resource without blocking an HTTP request."""

    try:
        organization_uuid = uuid.UUID(organization_id)
        source_uuid = uuid.UUID(source_id)

        with SessionLocal() as db:
            service = KnowledgeIndexingService(db)

            changed = service.index_source(
                organization_id=organization_uuid,
                source_type=source_type,
                source_id=source_uuid,
            )

            db.commit()

            return changed

    except (ValueError, SQLAlchemyError) as exc:
        # Retry transient database or processing errors with backoff.
        raise self.retry(
            exc=exc,
            countdown=min(30 * (self.request.retries + 1), 120),
        ) from exc

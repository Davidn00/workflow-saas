
"""Health and readiness endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from redis import Redis
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    summary="Check application health",
)
def health_check() -> dict[str, str]:
    """Report that the API process is responding."""

    return {"status": "ok"}


@router.get(
    "/health/ready",
    summary="Check service readiness",
)
def readiness_check(
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Verify that PostgreSQL and Redis are reachable."""

    settings = get_settings()
    redis_client: Redis | None = None

    try:
        db.execute(text("SELECT 1"))

        redis_client = Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=2,
            socket_timeout=2,
            decode_responses=True,
        )

        redis_client.ping()

    except Exception as exc:
        logger.warning(
            "Readiness check failed",
            extra={"exception_type": type(exc).__name__},
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dependencies are not ready",
        ) from None

    finally:
        if redis_client is not None:
            redis_client.close()

    return {"status": "ready"}

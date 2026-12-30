"""FastAPI application entry point."""

# Standard library
import logging
import time
import uuid
from collections.abc import Awaitable, Callable  # Types for call_next

# Third-party packages
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

# Application modules
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.observability import (
    HTTP_REQUEST_DURATION,
    HTTP_REQUESTS,
    request_id_context,
)

configure_logging()
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
    description=(
        "Multi-tenant SaaS platform for customer management, "
        "task coordination, and approval workflows."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

register_exception_handlers(app)

app.include_router(
    api_router,
    prefix=settings.api_v1_prefix,
)

# Allow the configured frontend origin to access the API.
# Authentication is performed through Bearer tokens, not cookies.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PATCH",
        "PUT",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept-Language",
        "X-Organization-ID",
        "Idempotency-Key",
    ],
)

logger = logging.getLogger(__name__)


@app.middleware("http")
async def request_observability_middleware(
    request: Request,
    # call_next receives the request and must be awaited to get the response
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Attach correlation IDs and collect HTTP metrics."""

    supplied_id = request.headers.get("X-Request-ID")

    # Accept only UUID identifiers to prevent log injection and
    # excessively large or arbitrary correlation identifiers.
    try:
        request_id = str(uuid.UUID(supplied_id)) if supplied_id else str(uuid.uuid4())
    except ValueError:
        request_id = str(uuid.uuid4())

    context_token = request_id_context.set(request_id)

    started_at = time.perf_counter()
    # Stays at 500 if call_next raises before returning a response
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code

        response.headers["X-Request-ID"] = request_id

        return response

    finally:
        # Runs on success and on failure, so every request is measured
        duration = time.perf_counter() - started_at

        # Use the route template to avoid one metric label per resource ID
        route = request.scope.get("route")
        route_name = getattr(route, "path", "unmatched")

        HTTP_REQUESTS.labels(
            request.method,
            route_name,
            str(status_code),
        ).inc()

        HTTP_REQUEST_DURATION.labels(
            request.method,
            route_name,
        ).observe(duration)

        logger.info(
            "HTTP request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": route_name,
                "status_code": status_code,
                "duration_seconds": round(duration, 6),
            },
        )

        # Restore the previous context to avoid leaking the ID
        request_id_context.reset(context_token)


@app.get(
    "/metrics",
    include_in_schema=False,
)
def metrics() -> Response:
    """Expose Prometheus metrics to internal monitoring systems."""

    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


@app.get(
    "/",
    tags=["Root"],
    summary="API information",
)
def root() -> dict[str, str]:
    """Return basic application information."""

    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "openapi": "/openapi.json",
    }

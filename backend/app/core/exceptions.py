"""Application exceptions and centralized HTTP error handlers."""

import logging
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.error_codes import get_error_message, resolve_locale

logger = logging.getLogger(__name__)


class ApplicationError(Exception):
    """Base exception for expected application errors."""

    def __init__(
        self,
        code: str,
        status_code: int = 400,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.status_code = status_code
        self.details = details


def build_error_response(
    request: Request,
    code: str,
    status_code: int,
    details: Mapping[str, Any] | None = None,
) -> JSONResponse:
    """Build a consistent, localized API error response."""

    locale = resolve_locale(request.headers.get("accept-language"))

    error: dict[str, Any] = {
        "code": code,
        "message": get_error_message(code, locale),
    }

    if details is not None:
        error["details"] = dict(details)

    return JSONResponse(
        status_code=status_code,
        content={"error": error},
        headers={"Content-Language": locale},
    )


async def application_error_handler(
    request: Request,
    exc: ApplicationError,
) -> JSONResponse:
    """Handle expected application errors."""

    return build_error_response(
        request=request,
        code=exc.code,
        status_code=exc.status_code,
        details=exc.details,
    )


async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle invalid request payloads without exposing internal data."""

    errors = [
        {
            "location": [str(item) for item in error["loc"]],
            "type": error["type"],
        }
        for error in exc.errors()
    ]

    return build_error_response(
        request=request,
        code="validation_error",
        status_code=422,
        details={"fields": errors},
    )


async def http_error_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    """Normalize framework HTTP exceptions."""

    code_by_status = {
        400: "application_error",
        401: "authentication_required",
        403: "permission_denied",
        404: "resource_not_found",
        409: "resource_conflict",
        422: "validation_error",
        503: "service_not_ready",
    }

    code = code_by_status.get(exc.status_code, "application_error")

    return build_error_response(
        request=request,
        code=code,
        status_code=exc.status_code,
    )


async def unexpected_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle unexpected exceptions without exposing implementation details."""

    logger.exception(
        "Unhandled application exception",
        extra={"path": request.url.path, "method": request.method},
    )

    return build_error_response(
        request=request,
        code="internal_error",
        status_code=500,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register centralized exception handlers."""

    @app.exception_handler(ApplicationError)
    async def _app_error(request: Request, exc: ApplicationError) -> JSONResponse:
        return await application_error_handler(request, exc)

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        return await validation_error_handler(request, exc)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return await http_error_handler(request, exc)

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        return await unexpected_error_handler(request, exc)

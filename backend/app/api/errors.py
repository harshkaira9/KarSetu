"""Exception handlers that render every error as RFC 7807 ``application/problem+json``.

Known application errors (:class:`~app.platform.errors.KarSetuError`) carry their own HTTP status
and problem shape. Framework validation errors become 422s. Anything unexpected is logged with
its correlation ID and returned as a generic 500 that leaks no internals.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.responses import JSONResponse

from app.platform.errors import KarSetuError, ValidationError
from app.platform.logging import get_logger

PROBLEM_CONTENT_TYPE = "application/problem+json"

_logger = get_logger("app.api.errors")


def _problem_response(problem: dict[str, Any], status_code: int) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content=problem, media_type=PROBLEM_CONTENT_TYPE
    )


async def _handle_karsetu_error(_request: Request, exc: KarSetuError) -> JSONResponse:
    return _problem_response(exc.to_problem(), exc.http_status)


async def _handle_validation_error(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Reshape FastAPI's validation errors into our ValidationError problem envelope.
    details = {
        ".".join(str(p) for p in err.get("loc", ())): err.get("msg", "invalid")
        for err in exc.errors()
    }
    problem = ValidationError("Request validation failed", details=details).to_problem()
    return _problem_response(problem, 422)


async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    _logger.error(
        "unhandled_exception",
        path=request.url.path,
        method=request.method,
        exc_info=exc,
    )
    problem = {
        "type": "about:blank",
        "title": "Internal Server Error",
        "status": 500,
        "code": "internal_error",
        "detail": "An unexpected error occurred.",
    }
    return _problem_response(problem, 500)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(KarSetuError, _handle_karsetu_error)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _handle_validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _handle_unexpected_error)

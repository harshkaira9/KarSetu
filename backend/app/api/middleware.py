"""Correlation-ID middleware.

Every request gets a correlation ID — taken from an inbound ``X-Request-ID`` header if present,
otherwise generated. It is bound to the logging context (so every log line for the request
carries it) and echoed back in the response header so clients and operators can trace a single
unit of work end to end.
"""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.platform.ids import new_correlation_id
from app.platform.logging import bind_correlation_id, clear_correlation_id

REQUEST_ID_HEADER = "X-Request-ID"


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        correlation_id = request.headers.get(REQUEST_ID_HEADER) or new_correlation_id()
        bind_correlation_id(correlation_id)
        request.state.correlation_id = correlation_id
        try:
            response = await call_next(request)
        finally:
            clear_correlation_id()
        response.headers[REQUEST_ID_HEADER] = correlation_id
        return response

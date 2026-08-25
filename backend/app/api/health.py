"""Liveness and readiness endpoints.

``/health`` is a pure liveness probe (process is up) with no dependencies. ``/ready`` is a
readiness probe that checks the backing services the app needs to serve traffic — the database
now, Redis and object storage as they are wired in. Sync ``def`` handlers so the blocking
health checks run in the threadpool rather than on the event loop.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, Response, status
from sqlalchemy import text

router = APIRouter(tags=["health"])


@router.get("/health", summary="Liveness probe")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready", summary="Readiness probe")
def ready(request: Request, response: Response) -> dict[str, Any]:
    checks: dict[str, str] = {}
    healthy = True

    engine = getattr(request.app.state, "engine", None)
    if engine is None:
        checks["database"] = "unconfigured"
        healthy = False
    else:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            checks["database"] = "ok"
        except Exception:
            checks["database"] = "error"
            healthy = False

    # Optional dependencies — only checked once wired into app.state.
    redis_client = getattr(request.app.state, "redis", None)
    if redis_client is not None:
        try:
            redis_client.ping()
            checks["redis"] = "ok"
        except Exception:
            checks["redis"] = "error"
            healthy = False

    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "ready" if healthy else "not_ready", "checks": checks}

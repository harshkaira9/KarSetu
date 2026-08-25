"""Application factory and ASGI entrypoint.

``create_app()`` builds the FastAPI app: structured logging, correlation-ID and CORS
middleware, RFC 7807 exception handlers, the ``/v1`` router, and a lifespan that owns the
database engine/session factory. The module-level ``app`` is what ``uvicorn app.main:app``
serves.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.api.errors import register_exception_handlers
from app.api.middleware import CorrelationIdMiddleware
from app.api.router import api_router
from app.platform.cache import Cache, create_redis_client
from app.platform.config import Settings, get_settings
from app.platform.db import create_db_engine, create_session_factory
from app.platform.logging import configure_logging, get_logger
from app.platform.storage import build_object_store


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    logger = get_logger("app.lifespan")

    engine = create_db_engine(settings.database_url)
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)

    redis_client = create_redis_client(settings.redis_url)
    app.state.redis = redis_client
    app.state.cache = Cache(redis_client, namespace=settings.redis_namespace)

    app.state.object_store = build_object_store(settings)

    logger.info(
        "startup_complete",
        app_env=settings.app_env,
        api_prefix=settings.api_v1_prefix,
        storage_provider=settings.storage_provider,
    )
    try:
        yield
    finally:
        engine.dispose()
        try:
            redis_client.close()
        except Exception:  # pragma: no cover - best-effort cleanup
            logger.warning("redis_close_failed")
        logger.info("shutdown_complete")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = settings or get_settings()
    configure_logging(level=settings.log_level, json_logs=settings.log_json)

    app = FastAPI(
        title=settings.app_name,
        version="0.0.0",
        lifespan=_lifespan,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )
    app.state.settings = settings

    # Correlation-ID middleware is added first so it sits inside CORS (added last = outermost),
    # ensuring even CORS-wrapped responses carry the request's X-Request-ID header.
    app.add_middleware(CorrelationIdMiddleware)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
            expose_headers=["X-Request-ID"],
        )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()

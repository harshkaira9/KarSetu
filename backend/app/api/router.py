"""The versioned ``/v1`` API router.

Aggregates all feature routers under a single prefix. In P0 only health/readiness are mounted;
auth and later feature routers attach here as they land.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api import health
from app.auth.router import router as auth_router

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth_router)

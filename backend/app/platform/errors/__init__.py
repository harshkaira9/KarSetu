"""Application error types. See :mod:`app.platform.errors.errors`."""

from app.platform.errors.errors import (
    AuthenticationError,
    ConflictError,
    InsufficientDataError,
    KarSetuError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitedError,
    TenantScopeError,
    ValidationError,
)

__all__ = [
    "KarSetuError",
    "ValidationError",
    "NotFoundError",
    "ConflictError",
    "AuthenticationError",
    "PermissionDeniedError",
    "RateLimitedError",
    "TenantScopeError",
    "InsufficientDataError",
]

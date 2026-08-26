"""Domain and application error types + the "insufficient data" first-class state.

These are framework-agnostic (no FastAPI import). The API layer translates them into
RFC 7807 ``application/problem+json`` responses (see :mod:`app.platform.errors` usage in
``app.main``). Keeping them pure means the domain layer can raise/return them without
depending on the web framework.

Design rules (docs/TECHNICAL_ARCHITECTURE_V1.md §28):
    * Every error carries a stable, machine-readable ``code`` and an HTTP status.
    * "Insufficient data" is a first-class state, never a hidden 500 — it has its own type.
    * Unexpected exceptions map to a generic 500 without leaking internals (done at the edge).
"""

from __future__ import annotations

from typing import Any


class KarSetuError(Exception):
    """Base class for all expected, mapped application errors.

    Subclasses set :attr:`code` and :attr:`http_status`. ``details`` carries structured,
    non-sensitive context safe to return to the caller.
    """

    code: str = "error"
    http_status: int = 500

    def __init__(
        self, message: str | None = None, *, details: dict[str, Any] | None = None
    ) -> None:
        self.message = message or self.__class__.__doc__ or self.code
        self.details: dict[str, Any] = details or {}
        super().__init__(self.message)

    def to_problem(self) -> dict[str, Any]:
        """Return an RFC 7807-shaped dict (without the request-specific ``instance``)."""
        problem: dict[str, Any] = {
            "type": f"about:blank#{self.code}",
            "title": self.code,
            "status": self.http_status,
            "detail": self.message,
            "code": self.code,
        }
        if self.details:
            problem["errors"] = self.details
        return problem


class ValidationError(KarSetuError):
    """The request was well-formed but failed domain/business validation."""

    code = "validation_error"
    http_status = 422


class NotFoundError(KarSetuError):
    """The requested resource does not exist (or is not visible to this tenant)."""

    code = "not_found"
    http_status = 404


class ConflictError(KarSetuError):
    """The request conflicts with the current state (e.g. a uniqueness violation)."""

    code = "conflict"
    http_status = 409


class AuthenticationError(KarSetuError):
    """Authentication is required or the provided credentials/session are invalid."""

    code = "authentication_required"
    http_status = 401


class PermissionDeniedError(KarSetuError):
    """The authenticated principal lacks permission for this action (RBAC)."""

    code = "permission_denied"
    http_status = 403


class RateLimitedError(KarSetuError):
    """Too many requests; the caller should retry later."""

    code = "rate_limited"
    http_status = 429


class TenantScopeError(KarSetuError):
    """An operation was attempted without an active tenant scope, or across tenants.

    This is a safety error: it should never surface to a well-behaved caller. It exists so
    that a missing org-scope is a loud failure rather than a silent cross-tenant read.
    """

    code = "tenant_scope_error"
    http_status = 500


class InsufficientDataError(KarSetuError):
    """A first-class state: the system cannot produce a confident result yet because
    required inputs are missing. This is NOT an internal error — it communicates that more
    data is needed, and lists the reasons.
    """

    code = "insufficient_data"
    http_status = 422

    def __init__(
        self,
        message: str | None = None,
        *,
        reasons: list[str] | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        merged = dict(details or {})
        if reasons:
            merged["reasons"] = reasons
        super().__init__(message or "Insufficient data to produce a result.", details=merged)
        self.reasons = reasons or []

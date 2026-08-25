"""Tenant scope context.

The active principal (user + the organizations they are acting within) is carried in a
:class:`contextvars.ContextVar` for the duration of a request or job. Repositories read it to
scope queries at the application layer, and the DB session pushes it into PostgreSQL session
settings so Row-Level Security can enforce the same boundary at the database layer.

This module is pure (no SQLAlchemy/FastAPI imports) so it is trivially testable.
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar, Token
from dataclasses import dataclass, field

from app.platform.errors import TenantScopeError


@dataclass(frozen=True, slots=True)
class PrincipalContext:
    """Who is acting, and within which organizations.

    ``org_ids`` is the set of organization IDs the principal may access in this unit of work.
    ``is_system`` marks trusted internal operations (e.g. a background job) for audit purposes;
    it does NOT bypass Row-Level Security.
    """

    user_id: uuid.UUID | None
    org_ids: tuple[uuid.UUID, ...] = field(default_factory=tuple)
    is_system: bool = False
    correlation_id: str | None = None

    @property
    def org_ids_csv(self) -> str:
        """Comma-separated org IDs for the PostgreSQL RLS session setting."""
        return ",".join(str(o) for o in self.org_ids)

    def allows_org(self, org_id: uuid.UUID) -> bool:
        return org_id in self.org_ids

    @classmethod
    def system(cls, *, correlation_id: str | None = None) -> PrincipalContext:
        """A system principal for internal/bootstrap operations (no org scope)."""
        return cls(user_id=None, org_ids=(), is_system=True, correlation_id=correlation_id)


_current: ContextVar[PrincipalContext | None] = ContextVar("karsetu_principal", default=None)


def set_principal(principal: PrincipalContext) -> Token[PrincipalContext | None]:
    """Set the active principal; returns a token for :func:`reset_principal`."""
    return _current.set(principal)


def get_principal() -> PrincipalContext | None:
    return _current.get()


def require_principal() -> PrincipalContext:
    """Return the active principal or raise :class:`TenantScopeError` if none is set.

    A missing scope is a loud failure by design — it prevents accidental cross-tenant or
    unscoped data access.
    """
    principal = _current.get()
    if principal is None:
        raise TenantScopeError("No active tenant scope; an operation requires a principal.")
    return principal


def reset_principal(token: Token[PrincipalContext | None]) -> None:
    _current.reset(token)


def clear_principal() -> None:
    _current.set(None)

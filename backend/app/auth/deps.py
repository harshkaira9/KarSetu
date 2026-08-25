"""FastAPI dependencies for auth: DB session, auth service, current-user, permission guards.

A single request-scoped DB session is shared (FastAPI caches ``Depends`` results), so
``get_current_user`` and the endpoint's ``AuthService`` operate on the same transaction, which
commits once when the request succeeds.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator

from fastapi import Depends, Request
from sqlalchemy.orm import Session as DbSession

from app.auth.domain.rbac import Permission, Role, has_permission
from app.auth.infra.models import User
from app.auth.service.service import AuthService
from app.platform.errors import AuthenticationError, PermissionDeniedError


def get_db(request: Request) -> Iterator[DbSession]:
    """Yield a request-scoped session; commit on success, roll back on error."""
    session_factory = request.app.state.session_factory
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_auth_service(request: Request, db: DbSession = Depends(get_db)) -> AuthService:
    settings = request.app.state.settings
    return AuthService(db, session_ttl_seconds=settings.session_ttl_seconds)


def get_current_user(
    request: Request, service: AuthService = Depends(get_auth_service)
) -> User:
    cookie_name = request.app.state.settings.session_cookie_name
    token = request.cookies.get(cookie_name)
    user = service.authenticate_session(token) if token else None
    if user is None:
        raise AuthenticationError("Not authenticated")
    return user


def require_permission(permission: Permission) -> Callable[[User], User]:
    """Return a dependency that ensures the current user's role grants ``permission``."""

    def _dependency(user: User = Depends(get_current_user)) -> User:
        try:
            role = Role(user.role)
        except ValueError as exc:
            raise PermissionDeniedError("Unknown role") from exc
        if not has_permission(role, permission):
            raise PermissionDeniedError("Insufficient permissions")
        return user

    return _dependency

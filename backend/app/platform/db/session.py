"""Unit-of-work helpers.

Two ways to open a session:

* :func:`tenant_transaction` — the default for tenant-scoped work. Opens a transaction, pushes
  the active principal into PostgreSQL RLS settings, yields the session, and commits (or rolls
  back on error). Because the settings are transaction-local, scope cannot leak across pooled
  connections.
* :func:`global_transaction` — for genuinely global tables that are not org-scoped (e.g. the
  user identity table consulted during login, before any org context exists). No RLS settings
  are applied. Use sparingly and never for tenant data.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session, sessionmaker

from app.platform.tenancy.context import PrincipalContext
from app.platform.tenancy.rls import apply_rls_guc


@contextmanager
def tenant_transaction(
    session_factory: sessionmaker[Session], principal: PrincipalContext
) -> Iterator[Session]:
    """Open a tenant-scoped transaction with RLS settings applied for ``principal``."""
    session = session_factory()
    try:
        with session.begin():
            apply_rls_guc(session.connection(), principal)
            yield session
    finally:
        session.close()


@contextmanager
def global_transaction(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    """Open a transaction WITHOUT tenant scoping (global tables only)."""
    session = session_factory()
    try:
        with session.begin():
            yield session
    finally:
        session.close()

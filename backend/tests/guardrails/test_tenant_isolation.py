"""Tenant-isolation guardrail.

Proves the two independent isolation layers on the canonical org-scoped table
(``tenant_samples``):

* **Database (RLS):** with the policy from migration ``0003``, a connection scoped to org A sees
  only org A's rows, cannot write rows for another org, and an *unscoped* connection sees
  nothing (default-deny). These run under ``SET LOCAL ROLE`` so RLS actually binds — see the
  conftest note about superusers bypassing RLS.
* **Application (repository):** :class:`OrgScopedRepository` filters reads and rejects writes by
  the active principal's ``org_id`` set, independently of RLS.

Requires a real PostgreSQL (``DATABASE_URL``); skipped otherwise.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from app.platform.db.repository import OrgScopedRepository
from app.platform.errors import TenantScopeError
from app.platform.money import Money
from app.platform.tenancy.context import (
    PrincipalContext,
    reset_principal,
    set_principal,
)
from app.platform.tenancy.rls import apply_rls_guc
from app.platform.tenancy.sample_models import TenantScopedSample
from tests.conftest import RLS_TEST_ROLE

pytestmark = [pytest.mark.integration, pytest.mark.guardrail]


class _SampleRepo(OrgScopedRepository[TenantScopedSample]):
    model = TenantScopedSample


@contextmanager
def _rls_session(
    session_factory: sessionmaker[Session],
    principal: PrincipalContext | None = None,
    *,
    restricted: bool = True,
) -> Iterator[Session]:
    """Open a transaction and optionally push the RLS scope."""
    session = session_factory()
    try:
        with session.begin():
            connection = session.connection()

            if principal is not None:
                apply_rls_guc(connection, principal)

            if restricted:
                connection.execute(
                    text(f"SET LOCAL ROLE {RLS_TEST_ROLE}")
                )

            yield session
    finally:
        session.close()


def _seed(
    session_factory: sessionmaker[Session],
    principal: PrincipalContext,
    org_id: uuid.UUID,
    label: str,
    amount: Money,
) -> None:
    with _rls_session(session_factory, principal) as session:
        session.add(
            TenantScopedSample(
                org_id=org_id,
                label=label,
                amount=amount,
            )
        )


# --------------------------------------------------------------------------------------------
# Database layer: Row-Level Security
# --------------------------------------------------------------------------------------------

def test_rls_read_isolation(
    session_factory: sessionmaker[Session],
    principal_a: PrincipalContext,
    principal_b: PrincipalContext,
    org_a: uuid.UUID,
    org_b: uuid.UUID,
) -> None:
    _seed(
        session_factory,
        principal_a,
        org_a,
        "invoice-a",
        Money.from_rupees("10.00"),
    )
    _seed(
        session_factory,
        principal_b,
        org_b,
        "invoice-b",
        Money.from_rupees("20.00"),
    )

    with _rls_session(session_factory, principal_a) as session:
        visible = session.execute(
            select(TenantScopedSample)
        ).scalars().all()

    assert {row.org_id for row in visible} == {org_a}

    with _rls_session(session_factory, principal_b) as session:
        visible = session.execute(
            select(TenantScopedSample)
        ).scalars().all()

    assert {row.org_id for row in visible} == {org_b}


def test_rls_blocks_cross_tenant_insert(
    session_factory: sessionmaker[Session],
    principal_a: PrincipalContext,
    org_b: uuid.UUID,
) -> None:
    # Scope is org A; writing a row stamped for org B must be rejected by the WITH CHECK clause,
    # even though we bypass the application-layer repository here to test the DB in isolation.
    with (
        pytest.raises(DBAPIError) as excinfo,
        _rls_session(session_factory, principal_a) as session,
    ):
        session.add(
            TenantScopedSample(
                org_id=org_b,
                label="smuggled",
                amount=Money.from_paise(1),
            )
        )
        session.flush()

    assert "row-level security" in str(excinfo.value).lower()


def test_rls_default_deny_without_scope(
    session_factory: sessionmaker[Session],
    principal_a: PrincipalContext,
    org_a: uuid.UUID,
) -> None:
    _seed(
        session_factory,
        principal_a,
        org_a,
        "invoice-a",
        Money.from_rupees("5.00"),
    )

    # No scope pushed -> current_setting(...) is NULL -> policy matches no rows.
    with _rls_session(session_factory, principal=None) as session:
        count = session.execute(
            select(func.count()).select_from(TenantScopedSample)
        ).scalar_one()

    assert count == 0


# --------------------------------------------------------------------------------------------
# Application layer: OrgScopedRepository (independent of RLS)
# --------------------------------------------------------------------------------------------

def test_repository_read_isolation(
    session_factory: sessionmaker[Session],
    principal_a: PrincipalContext,
    principal_b: PrincipalContext,
    org_a: uuid.UUID,
    org_b: uuid.UUID,
) -> None:
    _seed(
        session_factory,
        principal_a,
        org_a,
        "invoice-a",
        Money.from_rupees("10.00"),
    )
    _seed(
        session_factory,
        principal_b,
        org_b,
        "invoice-b",
        Money.from_rupees("20.00"),
    )

    # restricted=False -> RLS is bypassed (superuser), so ONLY the repository's org filter
    # is doing the isolation here.
    token = set_principal(principal_a)

    try:
        with _rls_session(
            session_factory,
            principal_a,
            restricted=False,
        ) as session:
            rows = _SampleRepo(session).list()

        assert {row.org_id for row in rows} == {org_a}
    finally:
        reset_principal(token)


def test_repository_rejects_out_of_scope_write(
    session_factory: sessionmaker[Session],
    principal_a: PrincipalContext,
    org_b: uuid.UUID,
) -> None:
    token = set_principal(principal_a)

    try:
        with _rls_session(
            session_factory,
            principal_a,
            restricted=False,
        ) as session:
            repo = _SampleRepo(session)

            with pytest.raises(TenantScopeError):
                repo.add(
                    TenantScopedSample(
                        org_id=org_b,
                        label="x",
                        amount=Money.zero(),
                    )
                )
    finally:
        reset_principal(token)
"""Audit append-only guardrail.

The audit trail must be tamper-evident: rows can be inserted but never updated or deleted. This
is enforced at the database by the ``BEFORE UPDATE`` / ``BEFORE DELETE`` triggers created in
migration ``0001_baseline`` (defence in depth alongside the insert-only :class:`AuditWriter`).

Triggers fire regardless of the connecting role (unlike RLS, they are not bypassed by
superusers), so these tests need no role juggling. ``audit_logs`` is a global table (no RLS).

Requires a real PostgreSQL (``DATABASE_URL``); skipped otherwise.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from app.platform.audit.models import AuditLog
from app.platform.audit.writer import AuditWriter
from app.platform.db.session import global_transaction
from app.platform.tenancy.context import PrincipalContext

pytestmark = [pytest.mark.integration, pytest.mark.guardrail]


def _insert_one(session_factory: sessionmaker[Session]) -> uuid.UUID:
    with global_transaction(session_factory) as session:
        entry = AuditWriter(session).record(
            action="test.event",
            target_type="thing",
            target_id="1",
            principal=PrincipalContext.system(),
        )
        session.flush()
        return entry.id


def test_audit_insert_is_allowed(session_factory: sessionmaker[Session]) -> None:
    _insert_one(session_factory)
    with global_transaction(session_factory) as session:
        count = session.execute(select(func.count()).select_from(AuditLog)).scalar_one()
    assert count == 1


def test_audit_update_is_rejected(session_factory: sessionmaker[Session]) -> None:
    audit_id = _insert_one(session_factory)
    with pytest.raises(DBAPIError) as excinfo:  # noqa: PT012 -- statement must be in the block
        with global_transaction(session_factory) as session:
            session.execute(
                text("UPDATE audit_logs SET action = :a WHERE id = :i"),
                {"a": "tampered", "i": audit_id},
            )
    assert "append-only" in str(excinfo.value).lower()


def test_audit_delete_is_rejected(session_factory: sessionmaker[Session]) -> None:
    audit_id = _insert_one(session_factory)
    with pytest.raises(DBAPIError) as excinfo:  # noqa: PT012 -- statement must be in the block
        with global_transaction(session_factory) as session:
            session.execute(text("DELETE FROM audit_logs WHERE id = :i"), {"i": audit_id})
    assert "append-only" in str(excinfo.value).lower()

    # And the row is still there.
    with global_transaction(session_factory) as session:
        count = session.execute(select(func.count()).select_from(AuditLog)).scalar_one()
    assert count == 1

# ruff: noqa: S608

"""Shared test fixtures.

Two tiers of tests live here:

* **unit** — pure, no external services. They run everywhere, including the offline sandbox.
* **integration / guardrail** — require a real PostgreSQL. They are skipped automatically when
  ``DATABASE_URL`` is not set, so a machine without Postgres still gets a green (unit-only) run.
  CI sets ``DATABASE_URL`` to a throwaway database and runs the full suite.

Schema for the DB-backed tests is built by running the real Alembic migrations (not
``metadata.create_all``) — that is the only way the Row-Level Security policies, triggers, and
constraints defined in the migrations are exercised.

Honest RLS note: a PostgreSQL superuser (the default role in most CI Postgres images) bypasses
RLS even when a table is ``FORCE``d. To prove isolation we therefore create a dedicated
non-superuser role (:data:`RLS_TEST_ROLE`) and run the isolation assertions under ``SET LOCAL
ROLE`` — mirroring the least-privilege role the runtime application uses in deployment.
"""

from __future__ import annotations

import logging
import os
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.platform.config import get_settings
from app.platform.db.engine import create_db_engine, create_session_factory
from app.platform.ids import new_uuid7
from app.platform.tenancy.context import PrincipalContext

BACKEND_DIR = Path(__file__).resolve().parent.parent

# Non-superuser role used to make RLS actually bind during tests.
RLS_TEST_ROLE = "karsetu_rls_test"


def _database_url_or_skip() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set — skipping DB-backed " "(integration/guardrail) tests")
    return url


def _run_migrations(database_url: str) -> None:
    """Upgrade a fresh database to head using the project's Alembic scripts."""
    from alembic import command
    from alembic.config import Config

    # env.py reads the URL from get_settings(); make sure it reflects DATABASE_URL.
    os.environ["DATABASE_URL"] = database_url
    get_settings.cache_clear()

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option(
        "script_location",
        str(BACKEND_DIR / "migrations"),
    )
    command.upgrade(cfg, "head")


def _ensure_rls_test_role(engine: Engine) -> None:
    """Create the non-superuser role and grant it DML on the sample table."""
    # RLS_TEST_ROLE is a hardcoded test constant, not user-controlled input.
    # Dynamic SQL is required because PostgreSQL identifiers cannot be passed
    # as normal SQL parameters.
    with engine.begin() as conn:
        conn.execute(
            text(
                f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1
                        FROM pg_roles
                        WHERE rolname = '{RLS_TEST_ROLE}'
                    ) THEN
                        CREATE ROLE {RLS_TEST_ROLE} NOLOGIN;
                    END IF;
                END $$;
                """
            )
        )

        conn.execute(text(f"GRANT USAGE ON SCHEMA public TO {RLS_TEST_ROLE}"))

        conn.execute(
            text(
                f"""
                GRANT SELECT, INSERT, UPDATE, DELETE
                ON tenant_samples, organizations, organization_memberships, gst_registrations,
                invoices, invoice_line_items
                TO {RLS_TEST_ROLE}
                """
            )
        )

    # Membership lets a non-superuser owner SET ROLE to it.
    # Superusers don't need it, so this is best-effort.
    try:
        with engine.begin() as conn:
            conn.execute(text(f"GRANT {RLS_TEST_ROLE} TO CURRENT_USER"))
    except Exception:
        logging.getLogger(__name__).debug(
            "Could not grant RLS test role to current user; continuing."
        )


@pytest.fixture(scope="session")
def pg_engine() -> Iterator[Engine]:
    """A migrated PostgreSQL engine, or skip if no ``DATABASE_URL``."""
    database_url = _database_url_or_skip()
    _run_migrations(database_url)

    engine = create_db_engine(database_url)
    _ensure_rls_test_role(engine)

    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def session_factory(
    pg_engine: Engine,
) -> sessionmaker[Session]:
    return create_session_factory(pg_engine)


@pytest.fixture(autouse=True)
def _clean_db_tables(
    request: pytest.FixtureRequest,
) -> Iterator[None]:
    """Truncate mutable test tables around DB-backed tests.

    ``TRUNCATE`` does not fire the row-level ``BEFORE DELETE`` trigger that makes
    ``audit_logs`` append-only, so it is safe cleanup here while the trigger
    still blocks ordinary DELETEs.
    """
    if "pg_engine" not in request.fixturenames and "session_factory" not in request.fixturenames:
        yield
        return

    engine: Engine = request.getfixturevalue("pg_engine")

    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE invoice_line_items, invoices, gst_registrations, "
                "organization_memberships, organizations, tenant_samples, audit_logs, users CASCADE"
            )
        )

    yield

    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE invoice_line_items, invoices, gst_registrations, "
                "organization_memberships, organizations, tenant_samples, audit_logs, users CASCADE"
            )
        )


@pytest.fixture
def org_a() -> uuid.UUID:
    return new_uuid7()


@pytest.fixture
def org_b() -> uuid.UUID:
    return new_uuid7()


@pytest.fixture
def principal_a(
    org_a: uuid.UUID,
) -> PrincipalContext:
    return PrincipalContext(
        user_id=new_uuid7(),
        org_ids=(org_a,),
    )


@pytest.fixture
def principal_b(
    org_b: uuid.UUID,
) -> PrincipalContext:
    return PrincipalContext(
        user_id=new_uuid7(),
        org_ids=(org_b,),
    )

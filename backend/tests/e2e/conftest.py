"""End-to-end fixtures: a real HTTP client bound to the application.

These tests exercise the whole stack the way a caller would — routing, dependency wiring,
cookie-based sessions, and the RFC 7807 error envelope — by driving the ASGI app through
Starlette's ``TestClient``.

Database wiring: ``create_app()`` installs a lifespan that builds its *own* engine and session
factory from ``settings.database_url``. That is the same database the session-scoped
:func:`pg_engine` fixture (in the root ``conftest``) has already migrated, because both resolve
``DATABASE_URL`` (``pg_engine`` sets it and clears the settings cache). Depending on ``pg_engine``
here therefore (a) guarantees the schema/RLS policies exist before the app starts and (b) makes
these tests skip cleanly when no database is configured, exactly like the other DB-backed tiers.

The client is function-scoped so every test starts with an empty cookie jar — no session token
leaks from one test into the next.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import Engine

if TYPE_CHECKING:
    # Import only for type-checkers; the runtime import is lazy (below) so unit-only runs, which
    # never request this fixture, don't need FastAPI installed to collect this conftest.
    from fastapi.testclient import TestClient


@pytest.fixture
def api_client(pg_engine: Engine) -> Iterator["TestClient"]:
    """Yield a ``TestClient`` for a freshly-built app with its lifespan running.

    ``pg_engine`` is requested (not used directly) so the migrated database and the RLS role are
    in place, and so the test is skipped when ``DATABASE_URL`` is unset.
    """
    from fastapi.testclient import TestClient

    from app.main import create_app

    # Entering the context manager runs the lifespan, which populates
    # ``app.state.session_factory`` — the dependency the auth endpoints rely on.
    with TestClient(create_app()) as client:
        yield client

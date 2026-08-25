"""End-to-end auth flow over HTTP: register → login → whoami → logout, plus failure paths.

Requires PostgreSQL (skipped without ``DATABASE_URL``, via the ``pg_engine`` dependency of the
``api_client`` fixture). These assertions pin the externally-observable contract: status codes,
the session cookie, and the RFC 7807 problem envelope — not internal implementation details.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

# End-to-end and DB-backed: both markers apply so the suite can select or skip appropriately.
pytestmark = [pytest.mark.e2e, pytest.mark.integration]

# 25 chars — comfortably above the 12-char policy floor (app.auth.domain.policy).
_PASSWORD = "correct horse battery staple"


def _unique_email() -> str:
    """A fresh address per test so registrations never collide across the shared database."""
    return f"user-{uuid.uuid4().hex[:12]}@example.com"


def test_register_login_me_logout_flow(api_client: "TestClient") -> None:
    email = _unique_email()

    # Register -> 201 with the created user; no session is issued yet.
    r = api_client.post(
        "/v1/auth/register",
        json={"email": email, "password": _PASSWORD, "full_name": "Asha Rao"},
    )
    assert r.status_code == 201, r.text
    created = r.json()
    assert created["email"] == email
    assert created["role"] == "member"  # default role
    assert created["mfa_enabled"] is False

    # Login -> 200, MFA not required, and a session cookie is set on the client.
    r = api_client.post("/v1/auth/login", json={"email": email, "password": _PASSWORD})
    assert r.status_code == 200, r.text
    login = r.json()
    assert login["mfa_required"] is False
    assert login["user"]["email"] == email
    assert api_client.cookies.get("karsetu_session")

    # Authenticated whoami -> 200 with the same identity.
    r = api_client.get("/v1/auth/me")
    assert r.status_code == 200, r.text
    assert r.json()["email"] == email

    # Logout -> 200 and the session cookie is cleared.
    r = api_client.post("/v1/auth/logout")
    assert r.status_code == 200, r.text
    assert r.json()["detail"] == "logged out"

    # With the session gone, whoami is now unauthorized.
    r = api_client.get("/v1/auth/me")
    assert r.status_code == 401, r.text


def test_login_with_wrong_password_is_unauthorized(api_client: "TestClient") -> None:
    email = _unique_email()
    api_client.post(
        "/v1/auth/register", json={"email": email, "password": _PASSWORD}
    ).raise_for_status()

    r = api_client.post(
        "/v1/auth/login", json={"email": email, "password": "wrong-" + _PASSWORD}
    )
    assert r.status_code == 401
    problem = r.json()
    assert problem["status"] == 401
    assert problem["code"] == "authentication_required"
    # No session cookie should be issued on a failed login.
    assert api_client.cookies.get("karsetu_session") is None


def test_me_without_session_is_unauthorized(api_client: "TestClient") -> None:
    r = api_client.get("/v1/auth/me")
    assert r.status_code == 401
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["code"] == "authentication_required"


def test_duplicate_registration_conflicts(api_client: "TestClient") -> None:
    email = _unique_email()
    first = api_client.post("/v1/auth/register", json={"email": email, "password": _PASSWORD})
    assert first.status_code == 201

    second = api_client.post("/v1/auth/register", json={"email": email, "password": _PASSWORD})
    assert second.status_code == 409
    assert second.json()["code"] == "conflict"


def test_registration_rejects_weak_password(api_client: "TestClient") -> None:
    # Shorter than the 12-char policy floor -> domain ValidationError -> 422 problem envelope.
    r = api_client.post(
        "/v1/auth/register",
        json={"email": _unique_email(), "password": "short"},
    )
    assert r.status_code == 422
    assert r.json()["code"] == "validation_error"

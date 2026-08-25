"""Unit tests for the auth domain: RBAC matrix, session tokens, password policy.

Pure (no argon2/pyotp/db) — the domain layer is intentionally dependency-light.
"""

from __future__ import annotations

import pytest

from app.auth.domain.policy import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
    validate_password,
)
from app.auth.domain.rbac import Permission, Role, has_permission, permissions_for
from app.auth.domain.sessions import (
    generate_session_token,
    hash_session_token,
    tokens_equal,
)
from app.platform.errors import ValidationError

pytestmark = pytest.mark.unit


# -- RBAC -------------------------------------------------------------------------------------
def test_owner_has_every_permission() -> None:
    assert permissions_for(Role.OWNER) == frozenset(Permission)
    for perm in Permission:
        assert has_permission(Role.OWNER, perm)


def test_viewer_is_read_only() -> None:
    assert has_permission(Role.VIEWER, Permission.USER_READ)
    assert has_permission(Role.VIEWER, Permission.ORG_READ)
    assert not has_permission(Role.VIEWER, Permission.USER_MANAGE)
    assert not has_permission(Role.VIEWER, Permission.ORG_MANAGE)


def test_admin_manages_but_member_does_not() -> None:
    assert has_permission(Role.ADMIN, Permission.ORG_MANAGE)
    assert has_permission(Role.ADMIN, Permission.USER_MANAGE)
    assert not has_permission(Role.MEMBER, Permission.ORG_MANAGE)
    assert has_permission(Role.MEMBER, Permission.RECON_READ)


def test_role_values_are_stable_strings() -> None:
    # Persisted representation must not drift silently.
    assert Role.MEMBER.value == "member"
    assert Permission.AUDIT_READ.value == "audit:read"


# -- session tokens ---------------------------------------------------------------------------
def test_session_token_is_high_entropy_and_unique() -> None:
    tokens = {generate_session_token() for _ in range(500)}
    assert len(tokens) == 500
    assert all(len(t) >= 40 for t in tokens)


def test_hash_is_deterministic_hex_sha256() -> None:
    token = generate_session_token()
    digest = hash_session_token(token)
    assert digest == hash_session_token(token)
    assert len(digest) == 64
    int(digest, 16)  # valid hex


def test_tokens_equal_uses_hash_comparison() -> None:
    token = generate_session_token()
    assert tokens_equal(token, hash_session_token(token))
    assert not tokens_equal(token, hash_session_token(generate_session_token()))


# -- password policy --------------------------------------------------------------------------
def test_valid_password_passes() -> None:
    validate_password("a" * MIN_PASSWORD_LENGTH)  # no exception


def test_short_password_rejected() -> None:
    with pytest.raises(ValidationError):
        validate_password("a" * (MIN_PASSWORD_LENGTH - 1))


def test_overlong_password_rejected() -> None:
    with pytest.raises(ValidationError):
        validate_password("a" * (MAX_PASSWORD_LENGTH + 1))


def test_blank_password_rejected() -> None:
    with pytest.raises(ValidationError):
        validate_password(" " * (MIN_PASSWORD_LENGTH + 2))

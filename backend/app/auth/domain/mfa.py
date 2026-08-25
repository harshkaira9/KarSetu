"""TOTP-based MFA foundation.

Provides the building blocks for time-based one-time-password MFA (RFC 6238) via ``pyotp``,
plus single-use recovery codes. This is the *foundation*: secret generation, provisioning URI
(for authenticator-app QR codes), code verification with a small clock-skew window, and hashed
recovery codes. Enforcement/enrolment flow lives in the service layer.

Recovery codes are high-entropy random tokens, so they are stored as SHA-256 hashes (same
reasoning as session tokens — a slow hash adds no meaningful protection for random secrets).
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

import pyotp

DEFAULT_ISSUER = "KarSetu"
RECOVERY_CODE_COUNT = 10
_RECOVERY_CODE_BYTES = 5  # -> 10 hex chars


def generate_totp_secret() -> str:
    """Return a new base32 TOTP secret to store (encrypted at rest) for the user."""
    return pyotp.random_base32()


def provisioning_uri(secret: str, account_name: str, issuer: str = DEFAULT_ISSUER) -> str:
    """Return an ``otpauth://`` URI to render as a QR code in an authenticator app."""
    return pyotp.TOTP(secret).provisioning_uri(name=account_name, issuer_name=issuer)


def verify_totp(secret: str, code: str, *, valid_window: int = 1) -> bool:
    """Verify a 6-digit TOTP ``code`` against ``secret`` (±``valid_window`` steps of skew)."""
    return bool(pyotp.TOTP(secret).verify(code, valid_window=valid_window))


def generate_recovery_codes(count: int = RECOVERY_CODE_COUNT) -> list[str]:
    """Return ``count`` fresh single-use recovery codes (raw; show once, store hashed)."""
    return [secrets.token_hex(_RECOVERY_CODE_BYTES) for _ in range(count)]


def hash_recovery_code(code: str) -> str:
    """Return the hex SHA-256 of a recovery code for storage/lookup."""
    return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()


def recovery_code_matches(code: str, expected_hash: str) -> bool:
    """Constant-time check of a presented recovery code against a stored hash."""
    return hmac.compare_digest(hash_recovery_code(code), expected_hash)

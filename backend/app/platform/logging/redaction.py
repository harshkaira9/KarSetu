"""Pure redaction helpers for structured logging.

Deliberately dependency-free (no structlog/framework imports) so the redaction policy can be
unit-tested in isolation and reused anywhere. Logs must never contain secrets, credentials,
session material, or raw money/PII fields.
"""

from __future__ import annotations

from typing import Any

REDACTED = "«redacted»"

# Substrings that mark a key as sensitive (matched case-insensitively).
SENSITIVE_KEY_SUBSTRINGS: frozenset[str] = frozenset(
    {
        "password",
        "passwd",
        "secret",
        "token",
        "session",
        "authorization",
        "cookie",
        "api_key",
        "apikey",
        "access_key",
        "secret_key",
        "private_key",
        "mfa_secret",
        "totp",
        "otp",
        "credential",
    }
)

_MAX_DEPTH = 6


def is_sensitive_key(key: str) -> bool:
    """Return True if a mapping key should have its value redacted."""
    lowered = key.lower()
    return any(marker in lowered for marker in SENSITIVE_KEY_SUBSTRINGS)


def redact_value(key: str, value: Any, *, _depth: int = 0) -> Any:
    """Redact ``value`` if ``key`` is sensitive; recurse into nested mappings/sequences."""
    if is_sensitive_key(key):
        return REDACTED
    return _redact_container(value, _depth=_depth)


def _redact_container(value: Any, *, _depth: int = 0) -> Any:
    if _depth >= _MAX_DEPTH:
        return value
    if isinstance(value, dict):
        return {k: redact_value(str(k), v, _depth=_depth + 1) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        redacted = [_redact_container(v, _depth=_depth + 1) for v in value]
        return type(value)(redacted)
    return value


def redact_mapping(data: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of ``data`` with sensitive values redacted (recursively)."""
    return {k: redact_value(str(k), v) for k, v in data.items()}

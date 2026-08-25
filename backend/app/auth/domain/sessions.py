"""Server-side session tokens.

Sessions are server-side: the client holds an opaque, high-entropy token in a cookie, and the
server stores only a SHA-256 hash of it. A stolen database therefore never yields usable session
tokens. Token generation and hashing live here (pure stdlib); the session record lifecycle lives
in infra/service.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

# 32 bytes of entropy -> ~43-char URL-safe token.
SESSION_TOKEN_BYTES = 32


def generate_session_token() -> str:
    """Return a fresh, URL-safe session token (raw secret; goes to the client cookie)."""
    return secrets.token_urlsafe(SESSION_TOKEN_BYTES)


def hash_session_token(token: str) -> str:
    """Return the hex SHA-256 of a session token (this is what the server persists/looks up).

    SHA-256 is appropriate here because the token is already high-entropy and random; a slow
    password hash (Argon2) is unnecessary and would only add lookup latency.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def tokens_equal(token: str, expected_hash: str) -> bool:
    """Constant-time comparison of a presented token against a stored hash."""
    return hmac.compare_digest(hash_session_token(token), expected_hash)

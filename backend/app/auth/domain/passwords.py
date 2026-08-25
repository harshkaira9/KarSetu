"""Argon2id password hashing.

Wraps ``argon2-cffi``'s :class:`PasswordHasher`, which defaults to the Argon2**id** variant
(the recommended choice: resistant to both GPU and side-channel attacks). The hasher owns its
cost parameters; ``needs_rehash`` lets us transparently upgrade stored hashes when parameters
change over time.

Only Argon2 is used for passwords — never SHA/MD5/bcrypt — per the frozen security invariant.
"""

from __future__ import annotations

from argon2 import PasswordHasher
from argon2 import exceptions as argon2_exceptions


class PasswordHasherService:
    """Hash and verify passwords with Argon2id."""

    def __init__(self, hasher: PasswordHasher | None = None) -> None:
        # Defaults are Argon2id with sensible cost parameters maintained by argon2-cffi.
        self._hasher = hasher or PasswordHasher()

    def hash(self, password: str) -> str:
        """Return an encoded Argon2id hash (includes salt + parameters)."""
        return self._hasher.hash(password)

    def verify(self, hashed: str, password: str) -> bool:
        """Return True if ``password`` matches ``hashed``; False on mismatch/invalid hash."""
        try:
            return self._hasher.verify(hashed, password)
        except (
            argon2_exceptions.VerifyMismatchError,
            argon2_exceptions.InvalidHashError,
            argon2_exceptions.VerificationError,
        ):
            return False

    def needs_rehash(self, hashed: str) -> bool:
        """Return True if ``hashed`` was produced with out-of-date parameters."""
        return self._hasher.check_needs_rehash(hashed)

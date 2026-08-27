"""Object storage abstraction.

The application only ever depends on the :class:`ObjectStore` protocol, never on a concrete
backend. Local dev/test uses MinIO (S3-compatible) via
:class:`~app.platform.storage.s3.S3ObjectStore` or the in-memory fake; production uses a
managed S3-compatible service in an India region. MinIO is never used in production
(enforced in settings).

All objects are private. Sharing happens exclusively through short-lived signed URLs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from app.platform.errors import NotFoundError


class ObjectStoreError(Exception):
    """Base error for object-storage failures."""


class ObjectNotFoundError(NotFoundError):
    """Raised when a requested object key does not exist."""


@dataclass(frozen=True, slots=True)
class StoredObject:
    """An object's bytes plus minimal metadata."""

    key: str
    data: bytes
    content_type: str | None = None


@runtime_checkable
class ObjectStore(Protocol):
    """The storage contract the rest of the app codes against."""

    def put_object(
        self,
        key: str,
        data: bytes,
        *,
        content_type: str | None = None,
    ) -> None:
        """Store ``data`` under ``key`` (overwrites)."""
        ...

    def get_object(self, key: str) -> bytes:
        """Return the object's bytes, or raise :class:`ObjectNotFoundError`."""
        ...

    def object_exists(self, key: str) -> bool:
        """Return True if ``key`` exists."""
        ...

    def delete_object(self, key: str) -> None:
        """Delete ``key`` (no error if absent)."""
        ...

    def generate_presigned_url(
        self,
        key: str,
        *,
        expires_in: int | None = None,
        method: str = "GET",
    ) -> str:
        """Return a short-lived signed URL for ``key``."""
        ...

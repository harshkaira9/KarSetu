"""In-memory object store — for unit tests and local fakes.

Implements :class:`~app.platform.storage.base.ObjectStore` structurally with a plain dict. No
network, no boto3 — so storage-dependent code can be tested without MinIO. Presigned URLs are
synthetic (not fetchable); they only prove the call path.
"""

from __future__ import annotations

from app.platform.storage.base import ObjectNotFoundError


class InMemoryObjectStore:
    """Dict-backed :class:`ObjectStore` implementation."""

    def __init__(self, *, base_url: str = "memory://karsetu", default_ttl: int = 900) -> None:
        self._objects: dict[str, tuple[bytes, str | None]] = {}
        self._base_url = base_url.rstrip("/")
        self._default_ttl = default_ttl

    def put_object(self, key: str, data: bytes, *, content_type: str | None = None) -> None:
        self._objects[key] = (data, content_type)

    def get_object(self, key: str) -> bytes:
        try:
            return self._objects[key][0]
        except KeyError as exc:
            raise ObjectNotFoundError(f"object not found: {key!r}") from exc

    def object_exists(self, key: str) -> bool:
        return key in self._objects

    def delete_object(self, key: str) -> None:
        self._objects.pop(key, None)

    def generate_presigned_url(
        self, key: str, *, expires_in: int | None = None, method: str = "GET"
    ) -> str:
        ttl = expires_in if expires_in is not None else self._default_ttl
        return f"{self._base_url}/{key}?method={method}&expires_in={ttl}"

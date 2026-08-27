"""A thin, namespaced cache over Redis.

Every key is prefixed with a namespace (from settings) so multiple environments or logical
areas can share a Redis instance without collisions. Values are JSON-serialized. This is a
cache only - set/get/delete/exists - with no queue or pub/sub surface.
"""

from __future__ import annotations

import json
from typing import Any

import redis


class Cache:
    """Namespaced JSON cache backed by Redis."""

    def __init__(self, client: redis.Redis, *, namespace: str = "karsetu") -> None:
        self._client = client
        self._namespace = namespace

    def _key(self, key: str) -> str:
        return f"{self._namespace}:{key}"

    def set(self, key: str, value: Any, *, ttl_seconds: int | None = None) -> None:
        """Store ``value`` (JSON-encoded); optionally expire after ``ttl_seconds``."""
        payload = json.dumps(value, separators=(",", ":")).encode("utf-8")
        self._client.set(self._key(key), payload, ex=ttl_seconds)

    def get(self, key: str) -> Any | None:
        """Return the decoded value, or ``None`` if the key is absent."""
        raw = self._client.get(self._key(key))
        if raw is None:
            return None
        if isinstance(raw, bytes):
            return json.loads(raw)
        if isinstance(raw, str):
            return json.loads(raw)
        raise TypeError(f"Redis cache returned unexpected type: {type(raw).__name__}")

    def delete(self, key: str) -> None:
        self._client.delete(self._key(key))

    def exists(self, key: str) -> bool:
        return bool(self._client.exists(self._key(key)))

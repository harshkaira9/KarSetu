"""Redis client construction and a health check.

Redis is used strictly as a cache/ephemeral store in P0. There is deliberately no job queue or
broker here — background processing arrives with the worker/job framework in a later phase.
"""

from __future__ import annotations

import redis


def create_redis_client(url: str) -> redis.Redis:
    """Create a Redis client. Bytes in/out (``decode_responses=False``) so the cache layer
    controls its own JSON (de)serialization."""
    return redis.Redis.from_url(url, decode_responses=False)


def check_redis(client: redis.Redis) -> bool:
    """Return True if the Redis server responds to PING."""
    try:
        return bool(client.ping())
    except Exception:
        return False

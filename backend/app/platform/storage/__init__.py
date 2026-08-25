"""Object storage abstraction (S3-compatible; MinIO for local dev/test only)."""

from app.platform.storage.base import (
    ObjectNotFoundError,
    ObjectStore,
    ObjectStoreError,
    StoredObject,
)
from app.platform.storage.factory import build_object_store
from app.platform.storage.memory import InMemoryObjectStore
from app.platform.storage.s3 import S3ObjectStore

__all__ = [
    "ObjectStore",
    "StoredObject",
    "ObjectStoreError",
    "ObjectNotFoundError",
    "InMemoryObjectStore",
    "S3ObjectStore",
    "build_object_store",
]

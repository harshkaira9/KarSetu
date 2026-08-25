"""Object-store construction from settings."""

from __future__ import annotations

from app.platform.config import Settings
from app.platform.storage.base import ObjectStore
from app.platform.storage.s3 import S3ObjectStore


def build_object_store(settings: Settings) -> ObjectStore:
    """Build the configured object store.

    Both ``minio`` and ``s3`` providers use :class:`S3ObjectStore` (MinIO is S3-compatible); the
    provider distinction — and the rule that production must never use MinIO — is enforced in
    :class:`~app.platform.config.Settings`.
    """
    return S3ObjectStore(
        bucket=settings.storage_bucket,
        endpoint_url=settings.storage_endpoint_url or None,
        region=settings.storage_region,
        access_key=settings.storage_access_key,
        secret_key=settings.storage_secret_key,
        signed_url_ttl=settings.storage_signed_url_ttl_seconds,
    )

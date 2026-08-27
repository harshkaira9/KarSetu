"""S3-compatible object store (boto3).

Serves both local MinIO (via ``endpoint_url``) and managed S3-compatible production services -
they speak the same API. Objects are written privately; access is granted only through
short-lived presigned URLs. Signature v4 is forced for broad compatibility (incl. MinIO and
India-region S3).
"""

from __future__ import annotations

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from app.platform.storage.base import ObjectNotFoundError, ObjectStoreError

_NOT_FOUND_CODES = {"NoSuchKey", "404", "NotFound"}


class S3ObjectStore:
    """:class:`ObjectStore` backed by an S3-compatible service."""

    def __init__(
        self,
        *,
        bucket: str,
        endpoint_url: str | None = None,
        region: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
        signed_url_ttl: int = 900,
    ) -> None:
        self._bucket = bucket
        self._ttl = signed_url_ttl
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=region,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
            ),
        )

    def put_object(
        self,
        key: str,
        data: bytes,
        *,
        content_type: str | None = None,
    ) -> None:
        try:
            if content_type:
                self._client.put_object(
                    Bucket=self._bucket,
                    Key=key,
                    Body=data,
                    ContentType=content_type,
                )
            else:
                self._client.put_object(
                    Bucket=self._bucket,
                    Key=key,
                    Body=data,
                )
        except ClientError as exc:  # pragma: no cover - network path
            raise ObjectStoreError(f"failed to store object {key!r}") from exc

    def get_object(self, key: str) -> bytes:
        try:
            resp = self._client.get_object(Bucket=self._bucket, Key=key)
            return resp["Body"].read()
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES:
                raise ObjectNotFoundError(f"object not found: {key!r}") from exc
            raise ObjectStoreError(f"failed to read object {key!r}") from exc  # pragma: no cover

    def object_exists(self, key: str) -> bool:
        try:
            self._client.head_object(Bucket=self._bucket, Key=key)
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES:
                return False
            raise ObjectStoreError(f"failed to stat object {key!r}") from exc  # pragma: no cover

    def delete_object(self, key: str) -> None:
        try:
            self._client.delete_object(Bucket=self._bucket, Key=key)
        except ClientError as exc:  # pragma: no cover - network path
            raise ObjectStoreError(f"failed to delete object {key!r}") from exc

    def generate_presigned_url(
        self,
        key: str,
        *,
        expires_in: int | None = None,
        method: str = "GET",
    ) -> str:
        operation = "put_object" if method.upper() == "PUT" else "get_object"
        return self._client.generate_presigned_url(
            operation,
            Params={"Bucket": self._bucket, "Key": key},
            ExpiresIn=expires_in if expires_in is not None else self._ttl,
        )

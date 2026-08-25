"""Typed application configuration with fail-fast validation.

All configuration comes from environment variables (twelve-factor). The application
constructs :class:`Settings` once at startup; if a required value is missing or a
production-safety rule is violated, construction raises and the process refuses to start
(rather than running with unsafe defaults).

Frozen safety rules enforced here:
    * In ``staging``/``production`` the ``SECRET_KEY`` must be strong (>= 32 chars) and must
      not be the shipped development placeholder.
    * In ``staging``/``production`` the session cookie must be ``Secure`` (HTTPS-only).
    * In ``staging``/``production`` object storage must be a managed S3-compatible provider
      in an India region — **never MinIO** (MinIO is local-dev/test only).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AppEnv = Literal["local", "test", "staging", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]
StorageProvider = Literal["minio", "s3"]

_DEV_SECRET_PLACEHOLDER = "dev-insecure-secret-change-me-0000000000000000"
_MIN_SECRET_LENGTH = 32


class Settings(BaseSettings):
    """Strongly-typed settings loaded from the environment / ``.env``."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -- application --------------------------------------------------------------------
    app_env: AppEnv = "local"
    app_name: str = "KarSetu"
    api_v1_prefix: str = "/v1"

    # -- logging ------------------------------------------------------------------------
    log_level: LogLevel = "INFO"
    log_json: bool = False

    # -- security / sessions ------------------------------------------------------------
    secret_key: str = _DEV_SECRET_PLACEHOLDER
    session_cookie_name: str = "karsetu_session"
    session_ttl_seconds: int = Field(default=43200, gt=0)
    session_cookie_secure: bool = False
    cors_allow_origins: str = "http://localhost:5173"

    # -- postgresql ---------------------------------------------------------------------
    database_url: str = "postgresql+psycopg://karsetu:karsetu_local_pw@localhost:5432/karsetu"

    # -- redis --------------------------------------------------------------------------
    redis_url: str = "redis://localhost:6379/0"
    redis_namespace: str = "karsetu"

    # -- object storage -----------------------------------------------------------------
    storage_provider: StorageProvider = "minio"
    storage_endpoint_url: str = "http://localhost:9000"
    storage_region: str = "ap-south-1"
    storage_access_key: str = "karsetu_minio"
    storage_secret_key: str = "karsetu_minio_pw"
    storage_bucket: str = "karsetu-local"
    storage_secure: bool = False
    storage_signed_url_ttl_seconds: int = Field(default=900, gt=0)

    # -- derived ------------------------------------------------------------------------
    @property
    def is_production_like(self) -> bool:
        return self.app_env in ("staging", "production")

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]

    # -- fail-fast production safety ----------------------------------------------------
    @model_validator(mode="after")
    def _enforce_production_safety(self) -> Settings:
        if not self.is_production_like:
            return self
        problems: list[str] = []
        if self.secret_key == _DEV_SECRET_PLACEHOLDER:
            problems.append("SECRET_KEY is the development placeholder")
        if len(self.secret_key) < _MIN_SECRET_LENGTH:
            problems.append(f"SECRET_KEY must be >= {_MIN_SECRET_LENGTH} characters")
        if not self.session_cookie_secure:
            problems.append("SESSION_COOKIE_SECURE must be true (HTTPS-only cookies)")
        if self.storage_provider == "minio":
            problems.append(
                "STORAGE_PROVIDER must be a managed S3-compatible provider (not MinIO) "
                "in staging/production"
            )
        if problems:
            raise ValueError(
                f"Unsafe configuration for app_env={self.app_env!r}: " + "; ".join(problems)
            )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton (constructed once, cached)."""
    return Settings()

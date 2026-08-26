"""Structured logging. See :mod:`app.platform.logging.setup`."""

from app.platform.logging.redaction import REDACTED, is_sensitive_key, redact_mapping
from app.platform.logging.setup import (
    bind_correlation_id,
    clear_correlation_id,
    configure_logging,
    get_correlation_id,
    get_logger,
)

__all__ = [
    "REDACTED",
    "bind_correlation_id",
    "clear_correlation_id",
    "configure_logging",
    "get_correlation_id",
    "get_logger",
    "is_sensitive_key",
    "redact_mapping",
]

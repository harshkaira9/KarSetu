"""Database platform: base, custom types, engine/session factories, repositories."""

from app.platform.db.base import (
    Base,
    OrgScopedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.platform.db.engine import create_db_engine, create_session_factory
from app.platform.db.repository import BaseRepository, OrgScopedRepository
from app.platform.db.session import global_transaction, tenant_transaction
from app.platform.db.types import MoneyType

__all__ = [
    "Base",
    "BaseRepository",
    "MoneyType",
    "OrgScopedMixin",
    "OrgScopedRepository",
    "TimestampMixin",
    "UUIDPrimaryKeyMixin",
    "create_db_engine",
    "create_session_factory",
    "global_transaction",
    "tenant_transaction",
]

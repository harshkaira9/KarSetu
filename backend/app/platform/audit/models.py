"""Append-only audit log model.

Every security- or money-relevant action writes one immutable row here. Immutability is
enforced at two levels: the application exposes no update/delete path (see
:class:`~app.platform.audit.writer.AuditWriter`, which only inserts), and the baseline migration
attaches a trigger that raises on UPDATE/DELETE. This is the tamper-evident trail, distinct from
operational logging (:mod:`app.platform.logging`).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.platform.db.base import Base, UUIDPrimaryKeyMixin


class AuditLog(UUIDPrimaryKeyMixin, Base):
    """One immutable audit entry.

    ``org_id`` is nullable because some auditable events (e.g. a failed login) occur before any
    organization context is established.
    """

    __tablename__ = "audit_logs"

    occurred_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(default=None, index=True)
    org_id: Mapped[uuid.UUID | None] = mapped_column(default=None, index=True)
    is_system: Mapped[bool] = mapped_column(default=False)
    action: Mapped[str] = mapped_column(String(100), index=True)
    target_type: Mapped[str | None] = mapped_column(String(100), default=None)
    target_id: Mapped[str | None] = mapped_column(String(64), default=None)
    correlation_id: Mapped[str | None] = mapped_column(String(64), default=None, index=True)
    summary: Mapped[dict[str, Any] | None] = mapped_column(JSONB, default=None)

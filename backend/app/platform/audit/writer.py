"""Audit writer — the only sanctioned way to create audit rows.

Exposes ``record()`` (INSERT) and nothing else: no update, no delete. Combined with the
database trigger from the baseline migration, this makes the audit trail append-only. The
``summary`` payload is passed through the same redaction policy as logging so secrets and
credentials never land in the audit table.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.platform.audit.models import AuditLog
from app.platform.clock import Clock, SystemClock
from app.platform.logging.redaction import redact_mapping
from app.platform.tenancy.context import PrincipalContext, get_principal


class AuditWriter:
    """Inserts append-only :class:`AuditLog` rows within the caller's session/transaction."""

    def __init__(self, session: Session, *, clock: Clock | None = None) -> None:
        self.session = session
        self._clock = clock or SystemClock()

    def record(
        self,
        *,
        action: str,
        target_type: str | None = None,
        target_id: str | uuid.UUID | None = None,
        org_id: uuid.UUID | None = None,
        summary: dict[str, Any] | None = None,
        principal: PrincipalContext | None = None,
    ) -> AuditLog:
        """Write one audit entry, deriving actor/org/correlation from the active principal.

        ``org_id`` may be passed explicitly; otherwise, if the principal is scoped to exactly one
        organization, that org is used.
        """
        principal = principal or get_principal()
        actor_user_id = principal.user_id if principal else None
        is_system = bool(principal.is_system) if principal else False
        correlation_id = principal.correlation_id if principal else None
        if org_id is None and principal and len(principal.org_ids) == 1:
            org_id = principal.org_ids[0]

        entry = AuditLog(
            occurred_at=self._clock.now(),
            actor_user_id=actor_user_id,
            org_id=org_id,
            is_system=is_system,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            correlation_id=correlation_id,
            summary=redact_mapping(summary) if summary is not None else None,
        )
        self.session.add(entry)
        return entry

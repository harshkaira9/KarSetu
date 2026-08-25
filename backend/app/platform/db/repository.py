"""Base repository classes.

Repositories are the only place that builds queries. :class:`OrgScopedRepository` filters every
read and validates every write against the active principal's ``org_ids``. This duplicates what
RLS enforces at the database — intentionally. If a policy is ever mis-configured, the
application layer still refuses to serve or write cross-tenant rows, and vice versa.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.platform.db.base import Base
from app.platform.errors import TenantScopeError
from app.platform.tenancy.context import PrincipalContext, require_principal

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """Holds a session and the mapped model class."""

    model: type[ModelT]

    def __init__(self, session: Session) -> None:
        self.session = session


class OrgScopedRepository(BaseRepository[ModelT]):
    """Repository for :class:`~app.platform.db.base.OrgScopedMixin` models.

    Every method enforces the active principal's org scope at the application layer.
    """

    def _principal(self) -> PrincipalContext:
        return require_principal()

    def _assert_writable(self, org_id: uuid.UUID) -> None:
        principal = self._principal()
        if not principal.allows_org(org_id):
            raise TenantScopeError(
                "Refusing to write a row for an organization outside the active scope."
            )

    def add(self, obj: ModelT) -> ModelT:
        """Persist ``obj`` after confirming its ``org_id`` is within scope."""
        org_id = getattr(obj, "org_id", None)
        if not isinstance(org_id, uuid.UUID):
            raise TenantScopeError("Org-scoped model is missing a valid org_id.")
        self._assert_writable(org_id)
        self.session.add(obj)
        return obj

    def get(self, entity_id: uuid.UUID) -> ModelT | None:
        """Fetch by id, restricted to the principal's organizations."""
        principal = self._principal()
        stmt = (
            select(self.model)
            .where(self.model.id == entity_id)  # type: ignore[attr-defined]
            .where(self.model.org_id.in_(principal.org_ids))  # type: ignore[attr-defined]
        )
        return self.session.scalars(stmt).first()

    def list(self) -> Sequence[ModelT]:
        """List all rows visible to the principal's organizations."""
        principal = self._principal()
        stmt = select(self.model).where(
            self.model.org_id.in_(principal.org_ids)  # type: ignore[attr-defined]
        )
        return self.session.scalars(stmt).all()

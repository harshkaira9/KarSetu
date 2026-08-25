"""A canonical org-scoped table used to *prove* the tenant-isolation machinery.

This is deliberately not a business table. It exists so the platform can demonstrate — and
CI can assert — that the two independent isolation layers actually work end to end:

    1. Application layer: :class:`~app.platform.db.repository.OrgScopedRepository` filters every
       read/write by the active principal's ``org_id`` set.
    2. Database layer: PostgreSQL Row-Level Security (see migration ``0003_tenant_sample``)
       enforces the same boundary even if a query bypasses the repository.

It also carries a :class:`~app.platform.db.types.MoneyType` column so the money-in-the-database
invariant (integer paise in a ``BIGINT``, never float) is exercised by the same fixtures.

Feature milestones (P1+) introduce real org-scoped tables; they follow exactly this shape:
inherit :class:`OrgScopedMixin`, and add a matching RLS policy in their migration.
"""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.platform.db.base import Base, OrgScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.platform.db.types import MoneyType
from app.platform.money import Money


class TenantScopedSample(UUIDPrimaryKeyMixin, TimestampMixin, OrgScopedMixin, Base):
    """An org-scoped row with a monetary amount. See module docstring — this is a test/reference
    fixture for the isolation guardrail, not a product entity."""

    __tablename__ = "tenant_samples"

    label: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[Money] = mapped_column(MoneyType, nullable=False)

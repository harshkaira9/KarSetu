"""P1 organization, membership, and GST registration persistence models.

Users remain global identities. Organization membership grants a user a role within one
organization, and GST registrations are the organization-scoped compliance units used by
later P1 features.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.auth.domain.rbac import Role
from app.auth.infra.models import User
from app.platform.db.base import Base, OrgScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Organization(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Tenant root identified by ``id`` (the value carried as child rows' ``org_id``)."""

    __tablename__ = "organizations"

    legal_name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    memberships: Mapped[list[OrganizationMembership]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    gst_registrations: Mapped[list[GSTRegistration]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )


class OrganizationMembership(UUIDPrimaryKeyMixin, TimestampMixin, OrgScopedMixin, Base):
    """A global user's role within one organization."""

    __tablename__ = "organization_memberships"
    __table_args__ = (
        CheckConstraint(
            "role IN ('owner', 'admin', 'member', 'viewer')",
            name="ck_organization_memberships_valid_role",
        ),
        UniqueConstraint("org_id", "user_id", name="uq_organization_memberships_org_user"),
    )

    org_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), default=Role.MEMBER.value, nullable=False)
    organization: Mapped[Organization] = relationship(back_populates="memberships")
    user: Mapped[User] = relationship()


class GSTRegistration(UUIDPrimaryKeyMixin, TimestampMixin, OrgScopedMixin, Base):
    """A GSTIN registered to an organization and its filing configuration."""

    __tablename__ = "gst_registrations"
    __table_args__ = (
        CheckConstraint(
            "filing_frequency IN ('monthly', 'qrmp')",
            name="ck_gst_registrations_valid_filing_frequency",
        ),
        UniqueConstraint("org_id", "gstin", name="uq_gst_registrations_org_gstin"),
    )

    org_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    gstin: Mapped[str] = mapped_column(String(15), index=True, nullable=False)
    filing_frequency: Mapped[str] = mapped_column(
        String(20), default="monthly", nullable=False
    )
    turnover_band: Mapped[str | None] = mapped_column(String(50), default=None)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    organization: Mapped[Organization] = relationship(back_populates="gst_registrations")

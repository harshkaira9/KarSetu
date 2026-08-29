"""organization tenancy foundation

Creates the P1 organization root, organization memberships, and GST registrations. The
organization table is the tenant root, so its RLS predicate compares its ``id`` to the active
organization scope; child tables use their required ``org_id`` keys.

Revision ID: 0004_organization_tenancy
Revises: 0003_tenant_sample
Create Date: 2026-08-29
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_organization_tenancy"
down_revision: str | None = "0003_tenant_sample"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_GUC = "app.current_org_ids"


def _scope_predicate(column: str) -> str:
    return f"""
        current_setting('{_GUC}', true) IS NOT NULL
        AND current_setting('{_GUC}', true) <> ''
        AND {column}::text = ANY (string_to_array(current_setting('{_GUC}', true), ','))
    """


def _create_rls_policy(table: str, scope_column: str) -> None:
    policy = f"pol_{table}_isolation"
    predicate = _scope_predicate(scope_column)
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"""
        CREATE POLICY {policy} ON {table}
            USING ({predicate})
            WITH CHECK ({predicate})
        """
    )


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("legal_name", sa.String(length=200), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name="pk_organizations"),
    )

    op.create_table(
        "organization_memberships",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", sa.String(length=20), server_default="member", nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "role IN ('owner', 'admin', 'member', 'viewer')",
            name="ck_organization_memberships_valid_role",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"], ["organizations.id"], name="fk_organization_memberships_org_id_organizations", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_organization_memberships_user_id_users", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_organization_memberships"),
        sa.UniqueConstraint("org_id", "user_id", name="uq_organization_memberships_org_user"),
    )
    op.create_index("ix_organization_memberships_org_id", "organization_memberships", ["org_id"])
    op.create_index("ix_organization_memberships_user_id", "organization_memberships", ["user_id"])

    op.create_table(
        "gst_registrations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("gstin", sa.String(length=15), nullable=False),
        sa.Column("filing_frequency", sa.String(length=20), server_default="monthly", nullable=False),
        sa.Column("turnover_band", sa.String(length=50), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "filing_frequency IN ('monthly', 'qrmp')",
            name="ck_gst_registrations_valid_filing_frequency",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"], ["organizations.id"], name="fk_gst_registrations_org_id_organizations", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_gst_registrations"),
        sa.UniqueConstraint("org_id", "gstin", name="uq_gst_registrations_org_gstin"),
    )
    op.create_index("ix_gst_registrations_org_id", "gst_registrations", ["org_id"])
    op.create_index("ix_gst_registrations_gstin", "gst_registrations", ["gstin"])

    _create_rls_policy("organizations", "id")
    _create_rls_policy("organization_memberships", "org_id")
    _create_rls_policy("gst_registrations", "org_id")


def downgrade() -> None:
    for table in ("gst_registrations", "organization_memberships", "organizations"):
        op.execute(f"DROP POLICY IF EXISTS pol_{table}_isolation ON {table}")

    op.drop_index("ix_gst_registrations_gstin", table_name="gst_registrations")
    op.drop_index("ix_gst_registrations_org_id", table_name="gst_registrations")
    op.drop_table("gst_registrations")
    op.drop_index("ix_organization_memberships_user_id", table_name="organization_memberships")
    op.drop_index("ix_organization_memberships_org_id", table_name="organization_memberships")
    op.drop_table("organization_memberships")
    op.drop_table("organizations")

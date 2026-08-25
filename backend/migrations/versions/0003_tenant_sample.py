"""tenant sample + Row-Level Security

Creates ``tenant_samples`` — a canonical org-scoped table (see
``app.platform.tenancy.sample_models``) used to prove tenant isolation — and applies the
PostgreSQL RLS policy that later org-scoped feature tables will mirror.

The policy is *default-deny*: a connection with no ``app.current_org_ids`` setting (or an empty
one) sees and can write **no** rows. ``current_setting(..., true)`` returns NULL when unset, and
the explicit NULL/'' guards make the deny unambiguous regardless of ``string_to_array`` empty
handling.

RLS is additionally ``FORCE``d so the policy applies even when the connecting role owns the
table. NOTE: superusers and roles with ``BYPASSRLS`` are never subject to RLS — the runtime
application must therefore connect as a least-privilege, non-superuser role. Migrations run as an
admin/owner role; the runtime role is a deployment concern.

Revision ID: 0003_tenant_sample
Revises: 0002_auth
Create Date: 2026-08-23
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_tenant_sample"
down_revision: str | None = "0002_auth"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLE = "tenant_samples"
_POLICY = "pol_tenant_samples_isolation"
# GUC read by the policy. MUST match app.platform.tenancy.rls.ORG_IDS_GUC.
_GUC = "app.current_org_ids"

# Default-deny org-membership predicate, reused for USING (visibility) and WITH CHECK (writes).
_PREDICATE = f"""
    current_setting('{_GUC}', true) IS NOT NULL
    AND current_setting('{_GUC}', true) <> ''
    AND org_id::text = ANY (string_to_array(current_setting('{_GUC}', true), ','))
"""


def upgrade() -> None:
    op.create_table(
        _TABLE,
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("label", sa.String(length=200), nullable=False),
        # Money is stored as integer paise in a BIGINT — never a float. (See MoneyType.)
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name="pk_tenant_samples"),
    )
    op.create_index("ix_tenant_samples_org_id", _TABLE, ["org_id"])

    # Enable + FORCE so the policy binds even for the table owner (defence in depth).
    op.execute(f"ALTER TABLE {_TABLE} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {_TABLE} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"""
        CREATE POLICY {_POLICY} ON {_TABLE}
            USING ({_PREDICATE})
            WITH CHECK ({_PREDICATE})
        """
    )


def downgrade() -> None:
    op.execute(f"DROP POLICY IF EXISTS {_POLICY} ON {_TABLE}")
    op.drop_index("ix_tenant_samples_org_id", table_name=_TABLE)
    op.drop_table(_TABLE)

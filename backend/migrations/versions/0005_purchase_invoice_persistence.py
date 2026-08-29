"""purchase invoice persistence foundation

``gst_registration_id`` is the foreign key to ``gst_registrations.id``. The technical
architecture's ``gstin_id`` denotes this same registration key; the explicit name avoids
confusing a UUID foreign key with the GSTIN's text value.

The import-batch amount hash required for the final idempotency natural key is not available
yet, so this migration intentionally adds no incomplete invoice uniqueness constraint.

Alembic's default ``alembic_version.version_num`` is ``VARCHAR(32)``, which cannot store this
revision ID. Upgrade widens it before Alembic records this revision. The column intentionally
remains widened on downgrade because Alembic updates the version row only after ``downgrade()``
returns, while it still contains this longer identifier.

Revision ID: 0005_purchase_invoice_persistence
Revises: 0004_organization_tenancy
Create Date: 2026-08-29
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_purchase_invoice_persistence"
down_revision: str | None = "0004_organization_tenancy"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_GUC = "app.current_org_ids"


def _scope_predicate() -> str:
    return f"""
        current_setting('{_GUC}', true) IS NOT NULL
        AND current_setting('{_GUC}', true) <> ''
        AND org_id::text = ANY (string_to_array(current_setting('{_GUC}', true), ','))
    """


def _create_rls_policy(table: str) -> None:
    predicate = _scope_predicate()
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"""
        CREATE POLICY pol_{table}_isolation ON {table}
            USING ({predicate})
            WITH CHECK ({predicate})
        """
    )


def upgrade() -> None:
    op.alter_column(
        "alembic_version",
        "version_num",
        existing_type=sa.String(length=32),
        type_=sa.String(length=64),
        existing_nullable=False,
    )

    op.create_table(
        "invoices",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("gst_registration_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("period", sa.String(length=7), nullable=False),
        sa.Column("supplier_gstin", sa.String(length=15), nullable=False),
        sa.Column("supplier_name", sa.String(length=200), nullable=True),
        sa.Column("invoice_number", sa.String(length=100), nullable=False),
        sa.Column("canonical_invoice_number", sa.String(length=100), nullable=False),
        sa.Column("invoice_date", sa.Date(), nullable=False),
        sa.Column(
            "invoice_type",
            sa.String(length=20),
            server_default="regular",
            nullable=False,
        ),
        sa.Column(
            "books_itc_eligibility",
            sa.String(length=20),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column("taxable_value_paise", sa.BigInteger(), nullable=False),
        sa.Column("igst_paise", sa.BigInteger(), nullable=False),
        sa.Column("cgst_paise", sa.BigInteger(), nullable=False),
        sa.Column("sgst_paise", sa.BigInteger(), nullable=False),
        sa.Column("cess_paise", sa.BigInteger(), nullable=False),
        sa.Column("irn", sa.String(length=64), nullable=True),
        sa.Column("source", sa.String(length=20), server_default="register", nullable=False),
        sa.Column("data_source", sa.String(length=20), server_default="user_upload", nullable=False),
        sa.Column("source_row_number", sa.Integer(), nullable=True),
        sa.Column("raw_source", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "source IN ('register', 'e_invoice', 'ocr')", name="ck_invoices_valid_source"
        ),
        sa.CheckConstraint(
            "data_source IN ('user_upload', 'derived', 'system', 'gstn_live')",
            name="ck_invoices_valid_data_source",
        ),
        sa.CheckConstraint(
            "invoice_type IN ('regular', 'debit_note', 'credit_note', 'import')",
            name="ck_invoices_valid_invoice_type",
        ),
        sa.CheckConstraint(
            "books_itc_eligibility IN ('eligible', 'ineligible', 'unknown')",
            name="ck_invoices_valid_books_itc_eligibility",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organizations.id"],
            name="fk_invoices_org_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["gst_registration_id"],
            ["gst_registrations.id"],
            name="fk_invoices_gst_registration_id_gst_registrations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_invoices"),
    )
    op.create_index("ix_invoices_org_id", "invoices", ["org_id"])
    op.create_index(
        "ix_invoices_org_gst_period_supplier_canonical_taxable",
        "invoices",
        [
            "org_id",
            "gst_registration_id",
            "period",
            "supplier_gstin",
            "canonical_invoice_number",
            "taxable_value_paise",
        ],
    )

    op.create_table(
        "invoice_line_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("invoice_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("hsn_sac", sa.String(length=20), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=True),
        sa.Column("rate_paise", sa.BigInteger(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organizations.id"],
            name="fk_invoice_line_items_org_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["invoice_id"],
            ["invoices.id"],
            name="fk_invoice_line_items_invoice_id_invoices",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_invoice_line_items"),
    )
    op.create_index("ix_invoice_line_items_org_id", "invoice_line_items", ["org_id"])
    op.create_index("ix_invoice_line_items_invoice_id", "invoice_line_items", ["invoice_id"])

    _create_rls_policy("invoices")
    _create_rls_policy("invoice_line_items")


def downgrade() -> None:
    for table in ("invoice_line_items", "invoices"):
        op.execute(f"DROP POLICY IF EXISTS pol_{table}_isolation ON {table}")

    op.drop_index("ix_invoice_line_items_invoice_id", table_name="invoice_line_items")
    op.drop_index("ix_invoice_line_items_org_id", table_name="invoice_line_items")
    op.drop_table("invoice_line_items")
    op.drop_index("ix_invoices_org_gst_period_supplier_canonical_taxable", table_name="invoices")
    op.drop_index("ix_invoices_org_id", table_name="invoices")
    op.drop_table("invoices")

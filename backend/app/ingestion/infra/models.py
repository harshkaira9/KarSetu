"""Persistence models for normalized purchase-register invoices.

``gst_registration_id`` is the explicit foreign-key name for the existing
``GSTRegistration`` entity. The technical architecture's ``gstin_id`` refers to this same
registration key; the entity's GSTIN text remains ``GSTRegistration.gstin``.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.auth.infra.tenancy_models import GSTRegistration, Organization
from app.platform.db.base import Base, OrgScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.platform.db.types import MoneyType
from app.platform.money import Money


class Invoice(UUIDPrimaryKeyMixin, TimestampMixin, OrgScopedMixin, Base):
    """A normalized inward purchase document from the buyer's books."""

    __tablename__ = "invoices"
    __table_args__ = (
        CheckConstraint(
            "source IN ('register', 'e_invoice', 'ocr')",
            name="ck_invoices_valid_source",
        ),
        CheckConstraint(
            "data_source IN ('user_upload', 'derived', 'system', 'gstn_live')",
            name="ck_invoices_valid_data_source",
        ),
        CheckConstraint(
            "invoice_type IN ('regular', 'debit_note', 'credit_note', 'import')",
            name="ck_invoices_valid_invoice_type",
        ),
        CheckConstraint(
            "books_itc_eligibility IN ('eligible', 'ineligible', 'unknown')",
            name="ck_invoices_valid_books_itc_eligibility",
        ),
    )

    org_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    gst_registration_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("gst_registrations.id", ondelete="CASCADE"), nullable=False
    )
    period: Mapped[str] = mapped_column(String(7), nullable=False)
    supplier_gstin: Mapped[str] = mapped_column(String(15), nullable=False)
    supplier_name: Mapped[str | None] = mapped_column(String(200), default=None)
    invoice_number: Mapped[str] = mapped_column(String(100), nullable=False)
    canonical_invoice_number: Mapped[str] = mapped_column(String(100), nullable=False)
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False)
    invoice_type: Mapped[str] = mapped_column(String(20), default="regular", nullable=False)
    books_itc_eligibility: Mapped[str] = mapped_column(
        String(20), default="unknown", nullable=False
    )
    taxable_value_paise: Mapped[Money] = mapped_column(MoneyType, nullable=False)
    igst_paise: Mapped[Money] = mapped_column(MoneyType, nullable=False)
    cgst_paise: Mapped[Money] = mapped_column(MoneyType, nullable=False)
    sgst_paise: Mapped[Money] = mapped_column(MoneyType, nullable=False)
    cess_paise: Mapped[Money] = mapped_column(MoneyType, nullable=False)
    irn: Mapped[str | None] = mapped_column(String(64), default=None)
    source: Mapped[str] = mapped_column(String(20), default="register", nullable=False)
    data_source: Mapped[str] = mapped_column(String(20), default="user_upload", nullable=False)
    source_row_number: Mapped[int | None] = mapped_column(Integer, default=None)
    raw_source: Mapped[dict[str, Any] | None] = mapped_column(JSONB, default=None)

    organization: Mapped[Organization] = relationship(backref="invoices")
    gst_registration: Mapped[GSTRegistration] = relationship(backref="invoices")
    line_items: Mapped[list[InvoiceLineItem]] = relationship(
        back_populates="invoice",
        cascade="all, delete-orphan",
    )


class InvoiceLineItem(UUIDPrimaryKeyMixin, TimestampMixin, OrgScopedMixin, Base):
    """Optional HSN/SAC-level detail belonging to one purchase invoice."""

    __tablename__ = "invoice_line_items"

    org_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invoices.id", ondelete="CASCADE"), index=True, nullable=False
    )
    hsn_sac: Mapped[str | None] = mapped_column(String(20), default=None)
    quantity: Mapped[int | None] = mapped_column(Integer, default=None)
    rate_paise: Mapped[Money | None] = mapped_column(MoneyType, default=None)

    invoice: Mapped[Invoice] = relationship(back_populates="line_items")

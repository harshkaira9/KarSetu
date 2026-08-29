"""Unit coverage for the P1 purchase-invoice persistence model shape."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import ForeignKeyConstraint

from app.auth.infra.tenancy_models import GSTRegistration, Organization
from app.ingestion.infra.models import Invoice, InvoiceLineItem
from app.platform.db.types import MoneyType
from app.platform.money import Money


def _invoice(organization: Organization, registration: GSTRegistration) -> Invoice:
    return Invoice(
        organization=organization,
        gst_registration=registration,
        period="2026-08",
        supplier_gstin="27ABCDE1234F1Z5",
        invoice_number="INV-001",
        canonical_invoice_number="INV001",
        invoice_date=date(2026, 8, 1),
        taxable_value_paise=Money.from_paise(10_000),
        igst_paise=Money.zero(),
        cgst_paise=Money.from_paise(900),
        sgst_paise=Money.from_paise(900),
        cess_paise=Money.zero(),
    )


def test_invoice_metadata_and_gst_registration_fk() -> None:
    foreign_keys = [
        constraint
        for constraint in Invoice.__table__.constraints
        if isinstance(constraint, ForeignKeyConstraint)
    ]

    assert Invoice.__tablename__ == "invoices"
    assert InvoiceLineItem.__tablename__ == "invoice_line_items"
    assert any(
        foreign_key.name == "fk_invoices_gst_registration_id_gst_registrations"
        for foreign_key in foreign_keys
    )


def test_invoice_monetary_columns_use_money_type() -> None:
    for column_name in (
        "taxable_value_paise",
        "igst_paise",
        "cgst_paise",
        "sgst_paise",
        "cess_paise",
    ):
        assert isinstance(Invoice.__table__.c[column_name].type, MoneyType)

    assert isinstance(InvoiceLineItem.__table__.c.rate_paise.type, MoneyType)


def test_invoice_relationships_link_organization_registration_and_line_items() -> None:
    org_id = uuid.uuid4()
    organization = Organization(id=org_id, legal_name="Example Private Limited")
    registration = GSTRegistration(org_id=org_id, gstin="27ABCDE1234F1Z5")
    invoice = _invoice(organization, registration)
    line_item = InvoiceLineItem(invoice=invoice, org_id=org_id, hsn_sac="998314")

    assert invoice.organization is organization
    assert invoice.gst_registration is registration
    assert invoice in organization.invoices
    assert invoice in registration.invoices
    assert line_item.invoice is invoice
    assert line_item in invoice.line_items


def test_invoice_has_no_incomplete_natural_key_uniqueness_constraint() -> None:
    assert not any(
        constraint.name and constraint.name.startswith("uq_invoices")
        for constraint in Invoice.__table__.constraints
    )

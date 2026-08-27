"""Tests for purchase-register row validation."""

from datetime import date
from decimal import Decimal

from app.ingestion.domain.models import PurchaseRegisterRow
from app.ingestion.domain.validation import validate_row


def make_row(**overrides: object) -> PurchaseRegisterRow:
    values = {
        "row_number": 2,
        "supplier_gstin": "27ABCDE1234F1Z5",
        "invoice_number": "INV-001",
        "invoice_date": date(2026, 8, 1),
        "taxable_value": Decimal("1000.00"),
        "igst": Decimal("180.00"),
        "cgst": Decimal("0"),
        "sgst": Decimal("0"),
        "cess": Decimal("0"),
    }
    values.update(overrides)
    return PurchaseRegisterRow(**values)


def test_validate_valid_row() -> None:
    errors = validate_row(make_row())

    assert errors == []


def test_validate_invalid_gstin() -> None:
    errors = validate_row(make_row(supplier_gstin="INVALID"))

    assert len(errors) == 1
    assert errors[0].field == "supplier_gstin"


def test_validate_empty_invoice_number() -> None:
    errors = validate_row(make_row(invoice_number="   "))

    assert len(errors) == 1
    assert errors[0].field == "invoice_number"


def test_validate_negative_amount() -> None:
    errors = validate_row(make_row(taxable_value=Decimal("-1.00")))

    assert len(errors) == 1
    assert errors[0].field == "taxable_value"

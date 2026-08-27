"""Tests for purchase-register row normalization."""

from datetime import date
from decimal import Decimal

from app.ingestion.service.normalizer import normalize_row


def test_normalize_valid_row() -> None:
    row = {
        "GSTIN": "27abcde1234f1z5",
        "Invoice Number": "INV-001",
        "Invoice Date": "2026-08-01",
        "Taxable Value": "1000.50",
        "IGST": "180.09",
        "CGST": "0",
        "SGST": "0",
        "CESS": "0",
    }

    result, errors = normalize_row(row, 2)

    assert errors == []
    assert result is not None
    assert result.supplier_gstin == "27ABCDE1234F1Z5"
    assert result.invoice_number == "INV-001"
    assert result.invoice_date == date(2026, 8, 1)
    assert result.taxable_value == Decimal("1000.50")
    assert result.igst == Decimal("180.09")
    assert result.total_tax == Decimal("180.09")
    assert result.total_value == Decimal("1180.59")


def test_normalize_missing_required_field() -> None:
    row = {
        "GSTIN": "27ABCDE1234F1Z5",
        "Invoice Date": "2026-08-01",
        "Taxable Value": "1000",
    }

    result, errors = normalize_row(row, 7)

    assert result is None
    assert len(errors) == 1
    assert errors[0].row_number == 7
    assert errors[0].field == "row"
    assert "Invoice Number" in errors[0].message


def test_normalize_invalid_decimal() -> None:
    row = {
        "GSTIN": "27ABCDE1234F1Z5",
        "Invoice Number": "INV-001",
        "Invoice Date": "2026-08-01",
        "Taxable Value": "not-a-number",
    }

    result, errors = normalize_row(row, 3)

    assert result is None
    assert len(errors) == 1
    assert errors[0].row_number == 3
    assert "Taxable Value" in errors[0].message

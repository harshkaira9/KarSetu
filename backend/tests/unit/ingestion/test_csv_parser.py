"""Tests for purchase-register CSV parsing."""

from io import StringIO

from app.ingestion.service.csv_parser import read_csv_rows


def test_read_csv_rows_returns_normalized_string_values() -> None:
    source = StringIO(
        "GSTIN,Invoice Number,Taxable Value\n"
        "27ABCDE1234F1Z5,INV-001,1000.50\n"
        "29ABCDE1234F1Z5,INV-002,2500.00\n"
    )

    rows, errors = read_csv_rows(source)

    assert errors == []
    assert len(rows) == 2
    assert rows[0]["GSTIN"] == "27ABCDE1234F1Z5"
    assert rows[0]["Invoice Number"] == "INV-001"
    assert rows[0]["Taxable Value"] == "1000.50"


def test_read_csv_rows_reports_missing_header() -> None:
    source = StringIO("")

    rows, errors = read_csv_rows(source)

    assert rows == []
    assert len(errors) == 1
    assert errors[0].field == "file"
    assert errors[0].row_number == 1


def test_read_csv_rows_reports_extra_values() -> None:
    source = StringIO(
        "GSTIN,Invoice Number\n"
        "27ABCDE1234F1Z5,INV-001,EXTRA\n"
    )

    rows, errors = read_csv_rows(source)

    assert rows == []
    assert len(errors) == 1
    assert errors[0].row_number == 2
    assert errors[0].field == "file"

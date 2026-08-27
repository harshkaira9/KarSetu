"""Convert parsed purchase-register rows into domain objects."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

from app.ingestion.domain.models import IngestionError, PurchaseRegisterRow


def _required(row: dict[str, str], field: str, row_number: int) -> str:
    value = row.get(field, "").strip()
    if not value:
        raise ValueError(f"Missing required field: {field}")
    return value


def _decimal(value: str, field: str, row_number: int) -> Decimal:
    try:
        return Decimal(value.strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"Invalid decimal value for {field}") from exc


def _date(value: str, field: str, row_number: int) -> date:
    try:
        return date.fromisoformat(value.strip())
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"Invalid date value for {field}; expected YYYY-MM-DD") from exc


def normalize_row(
    row: dict[str, str],
    row_number: int,
) -> tuple[PurchaseRegisterRow | None, list[IngestionError]]:
    """Convert one parsed CSV row into a validated domain-shaped row."""
    try:
        normalized = PurchaseRegisterRow(
            row_number=row_number,
            supplier_gstin=_required(row, "GSTIN", row_number).upper(),
            invoice_number=_required(row, "Invoice Number", row_number),
            invoice_date=_date(row.get("Invoice Date", ""), "Invoice Date", row_number),
            taxable_value=_decimal(
                _required(row, "Taxable Value", row_number),
                "Taxable Value",
                row_number,
            ),
            igst=_decimal(row.get("IGST", "0"), "IGST", row_number),
            cgst=_decimal(row.get("CGST", "0"), "CGST", row_number),
            sgst=_decimal(row.get("SGST", "0"), "SGST", row_number),
            cess=_decimal(row.get("CESS", "0"), "CESS", row_number),
        )
    except ValueError as exc:
        return None, [
            IngestionError(
                row_number=row_number,
                field="row",
                message=str(exc),
            )
        ]

    return normalized, []

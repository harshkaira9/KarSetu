"""Validation rules for normalized purchase-register rows."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from app.ingestion.domain.models import IngestionError, PurchaseRegisterRow

_GSTIN_PATTERN = re.compile(r"^[0-9A-Z]{15}$")


def validate_row(row: PurchaseRegisterRow) -> list[IngestionError]:
    """Validate one normalized purchase-register row."""
    errors: list[IngestionError] = []

    if not _GSTIN_PATTERN.fullmatch(row.supplier_gstin.upper()):
        errors.append(
            IngestionError(
                row_number=row.row_number,
                field="supplier_gstin",
                message="Supplier GSTIN must contain exactly 15 alphanumeric characters.",
                value=row.supplier_gstin,
            )
        )

    if not row.invoice_number.strip():
        errors.append(
            IngestionError(
                row_number=row.row_number,
                field="invoice_number",
                message="Invoice number is required.",
                value=row.invoice_number,
            )
        )

    if row.invoice_date > date.today():
        errors.append(
            IngestionError(
                row_number=row.row_number,
                field="invoice_date",
                message="Invoice date cannot be in the future.",
                value=row.invoice_date.isoformat(),
            )
        )

    monetary_fields = {
        "taxable_value": row.taxable_value,
        "igst": row.igst,
        "cgst": row.cgst,
        "sgst": row.sgst,
        "cess": row.cess,
    }

    for field, value in monetary_fields.items():
        if not isinstance(value, Decimal):
            errors.append(
                IngestionError(
                    row_number=row.row_number,
                    field=field,
                    message="Monetary value must be a Decimal.",
                    value=str(value),
                )
            )
        elif value < 0:
            errors.append(
                IngestionError(
                    row_number=row.row_number,
                    field=field,
                    message="Monetary value cannot be negative.",
                    value=str(value),
                )
            )

    return errors

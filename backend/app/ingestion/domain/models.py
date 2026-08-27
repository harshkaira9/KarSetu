"""Pure domain models for purchase-register ingestion.

These models contain no FastAPI, SQLAlchemy, or storage dependencies.
They represent normalized rows produced by the ingestion pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class PurchaseRegisterRow:
    """One normalized purchase-register row before database persistence."""

    row_number: int
    supplier_gstin: str
    invoice_number: str
    invoice_date: date
    taxable_value: Decimal
    igst: Decimal
    cgst: Decimal
    sgst: Decimal
    cess: Decimal

    @property
    def total_tax(self) -> Decimal:
        """Return the total GST amount for the row."""
        return self.igst + self.cgst + self.sgst + self.cess

    @property
    def total_value(self) -> Decimal:
        """Return taxable value plus total tax."""
        return self.taxable_value + self.total_tax


@dataclass(frozen=True, slots=True)
class IngestionError:
    """Validation error associated with one source row."""

    row_number: int
    field: str
    message: str
    value: str | None = None

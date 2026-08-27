"""CSV parsing for purchase-register uploads."""

from __future__ import annotations

import csv
from typing import TextIO

from app.ingestion.domain.models import IngestionError


def read_csv_rows(source: TextIO) -> tuple[list[dict[str, str]], list[IngestionError]]:
    """Read a CSV source and return rows plus structural errors."""
    reader = csv.DictReader(source)

    if not reader.fieldnames:
        return [], [
            IngestionError(
                row_number=1,
                field="file",
                message="CSV file must contain a header row.",
            )
        ]

    rows: list[dict[str, str]] = []
    errors: list[IngestionError] = []

    for row_number, row in enumerate(reader, start=2):
        if None in row:
            errors.append(
                IngestionError(
                    row_number=row_number,
                    field="file",
                    message="CSV row contains more values than the header.",
                )
            )
            continue

        rows.append({str(key): (value or "") for key, value in row.items()})

    return rows, errors

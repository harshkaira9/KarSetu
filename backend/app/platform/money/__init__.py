"""Integer-paise money value object. See :mod:`app.platform.money.money`."""

from app.platform.money.money import (
    INT64_MAX,
    INT64_MIN,
    PAISE_PER_RUPEE,
    Money,
    MoneyError,
)

__all__ = ["Money", "MoneyError", "PAISE_PER_RUPEE", "INT64_MAX", "INT64_MIN"]

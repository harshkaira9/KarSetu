"""Integer-paise money value object.

The single, safe representation of money across KarSetu. Money is stored and computed
as a 64-bit integer number of **paise** (1 rupee = 100 paise). Floating point is never
used for money — not in storage, not in arithmetic, not at any boundary.

Frozen decision (see docs/TECHNICAL_ARCHITECTURE_V1.md §F, §6.2):
    * Representation: ``int`` paise, constrained to signed 64-bit range (BIGINT).
    * Arithmetic: exact integer arithmetic. Addition/subtraction/negation and
      multiplication by an integer count. No division that could silently lose paise.
    * Rounding: happens in exactly ONE place — :meth:`Money.from_rupees` — when a
      rupee-denominated decimal is converted to paise, using ``ROUND_HALF_UP``
      (standard commercial rounding, consistent with GST rounding conventions).
      Once a value is in paise, arithmetic is exact and never rounds.
    * Formatting to a human string happens only at the edge (:meth:`format`).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Final

PAISE_PER_RUPEE: Final[int] = 100

# Signed 64-bit (PostgreSQL BIGINT) range. Money must always fit in a BIGINT column.
INT64_MAX: Final[int] = 2**63 - 1
INT64_MIN: Final[int] = -(2**63)

_TWO_PLACES: Final[Decimal] = Decimal("0.01")


class MoneyError(ValueError):
    """Raised when a money value or operation is invalid (e.g. float input, overflow)."""


def _ensure_int64(paise: int) -> int:
    if paise > INT64_MAX or paise < INT64_MIN:
        raise MoneyError(
            f"money value {paise} paise is outside the signed 64-bit range "
            f"[{INT64_MIN}, {INT64_MAX}]"
        )
    return paise


@dataclass(frozen=True, slots=True, order=True)
class Money:
    """An exact monetary amount, stored as integer paise.

    Construct via :meth:`from_paise`, :meth:`from_rupees`, :meth:`parse`, or :meth:`zero`.
    Direct construction ``Money(paise)`` is allowed but the classmethods document intent.
    """

    paise: int

    def __post_init__(self) -> None:
        # bool is a subclass of int — reject it explicitly to avoid True/False as money.
        if isinstance(self.paise, bool) or not isinstance(self.paise, int):
            raise MoneyError(
                f"paise must be an int, got {type(self.paise).__name__!r}. "
                "Floats are never allowed for money."
            )
        _ensure_int64(self.paise)

    # -- constructors ------------------------------------------------------------------
    @classmethod
    def zero(cls) -> Money:
        return cls(0)

    @classmethod
    def from_paise(cls, paise: int) -> Money:
        return cls(paise)

    @classmethod
    def from_rupees(cls, amount: str | int | Decimal) -> Money:
        """Convert a rupee-denominated amount to paise.

        Accepts ``str`` (e.g. ``"1234.56"``), ``int`` (whole rupees), or ``Decimal``.
        **Floats are rejected** because they cannot represent decimal money exactly.
        This is the single place rounding occurs (ROUND_HALF_UP to the nearest paisa).
        """
        if isinstance(amount, bool):
            raise MoneyError("bool is not a valid money amount")
        if isinstance(amount, float):
            raise MoneyError(
                "float is not allowed for money; pass a str, int, or Decimal "
                "(e.g. Money.from_rupees('1234.56'))"
            )
        if isinstance(amount, int):
            return cls(_ensure_int64(amount * PAISE_PER_RUPEE))
        if isinstance(amount, str):
            text = amount.strip().replace(",", "")
            if text == "":
                raise MoneyError("empty string is not a valid money amount")
            try:
                dec = Decimal(text)
            except InvalidOperation as exc:
                raise MoneyError(f"cannot parse money amount from {amount!r}") from exc
        elif isinstance(amount, Decimal):
            dec = amount
        else:
            raise MoneyError(f"unsupported money amount type: {type(amount).__name__!r}")

        if not dec.is_finite():
            raise MoneyError(f"money amount must be finite, got {amount!r}")
        paise_dec = (dec * PAISE_PER_RUPEE).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        return cls(_ensure_int64(int(paise_dec)))

    @classmethod
    def parse(cls, text: str) -> Money:
        """Alias for :meth:`from_rupees` restricted to string input."""
        return cls.from_rupees(text)

    # -- arithmetic (exact; integer paise only) ---------------------------------------
    def __add__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        return Money(_ensure_int64(self.paise + other.paise))

    def __sub__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        return Money(_ensure_int64(self.paise - other.paise))

    def __neg__(self) -> Money:
        return Money(_ensure_int64(-self.paise))

    def __abs__(self) -> Money:
        return Money(_ensure_int64(abs(self.paise)))

    def __mul__(self, factor: int) -> Money:
        """Multiply by an integer count/quantity. Float factors are rejected."""
        if isinstance(factor, bool) or not isinstance(factor, int):
            raise MoneyError(
                "money may only be multiplied by an int; got "
                f"{type(factor).__name__!r}. Use a rate/ratio type for percentages."
            )
        return Money(_ensure_int64(self.paise * factor))

    def __rmul__(self, factor: int) -> Money:
        return self.__mul__(factor)

    # -- predicates --------------------------------------------------------------------
    @property
    def is_zero(self) -> bool:
        return self.paise == 0

    @property
    def is_negative(self) -> bool:
        return self.paise < 0

    @property
    def is_positive(self) -> bool:
        return self.paise > 0

    # -- conversions / formatting (edge only) -----------------------------------------
    @property
    def rupees(self) -> Decimal:
        """Exact rupee value as a Decimal (never a float)."""
        return (Decimal(self.paise) / PAISE_PER_RUPEE).quantize(_TWO_PLACES)

    def to_rupees_str(self) -> str:
        """Plain rupee string for APIs, e.g. ``-1234.56`` (no symbol, no grouping)."""
        sign = "-" if self.paise < 0 else ""
        whole, frac = divmod(abs(self.paise), PAISE_PER_RUPEE)
        return f"{sign}{whole}.{frac:02d}"

    def format(self, *, symbol: str = "₹", grouping: bool = True) -> str:
        """Human-readable amount using the Indian numbering system, e.g. ``₹12,34,567.89``."""
        sign = "-" if self.paise < 0 else ""
        whole, frac = divmod(abs(self.paise), PAISE_PER_RUPEE)
        whole_str = _group_indian(whole) if grouping else str(whole)
        return f"{sign}{symbol}{whole_str}.{frac:02d}"

    def __str__(self) -> str:
        return self.format()

    def __repr__(self) -> str:
        return f"Money(paise={self.paise})"


_INDIAN_LAST_GROUP_SIZE = 3
_INDIAN_GROUP_SIZE = 2


def _group_indian(value: int) -> str:
    """Group an integer using the Indian system: last 3 digits, then groups of 2.

    Examples: 1234 -> '1,234'; 1234567 -> '12,34,567'.
    """
    s = str(value)
    if len(s) <= _INDIAN_LAST_GROUP_SIZE:
        return s

    head, tail = (
        s[:-_INDIAN_LAST_GROUP_SIZE],
        s[-_INDIAN_LAST_GROUP_SIZE:],
    )
    parts: list[str] = []

    while len(head) > _INDIAN_GROUP_SIZE:
        parts.insert(0, head[-_INDIAN_GROUP_SIZE:])
        head = head[:-_INDIAN_GROUP_SIZE]

    parts.insert(0, head)
    return ",".join(parts) + "," + tail

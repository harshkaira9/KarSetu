"""Custom SQLAlchemy column types.

:class:`MoneyType` is the ONLY sanctioned way to persist monetary values. It stores integer
paise in a ``BIGINT`` column and round-trips through :class:`~app.platform.money.Money`, so the
"never float, never lose precision" invariant holds all the way to the database.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger
from sqlalchemy.types import TypeDecorator

from app.platform.money import Money

if TYPE_CHECKING:
    from sqlalchemy.engine.interfaces import Dialect


class MoneyType(TypeDecorator[Money]):
    """Persist :class:`Money` as ``BIGINT`` paise.

    Binds accept a :class:`Money` (preferred) or a raw ``int`` paise; results always come back
    as :class:`Money`. Floats are rejected - they must never touch money.
    """

    impl = BigInteger
    cache_ok = True

    def process_bind_param(self, value: object, dialect: Dialect) -> int | None:
        if value is None:
            return None
        if isinstance(value, Money):
            return value.paise
        if isinstance(value, bool):
            raise TypeError("bool is not a valid money value")
        if isinstance(value, int):
            return value
        raise TypeError(f"MoneyType expects Money or int paise, got {type(value).__name__!r}")

    def process_result_value(self, value: object, dialect: Dialect) -> Money | None:
        if value is None:
            return None
        if isinstance(value, int):
            return Money(value)
        raise TypeError(
            f"MoneyType expected int from database, got {type(value).__name__!r}"
        )
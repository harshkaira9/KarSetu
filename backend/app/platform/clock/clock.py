"""Injectable clock.

No code in KarSetu reads the wall clock directly. Instead, services and engines receive a
:class:`Clock` and call :meth:`Clock.now`. This keeps time-dependent behaviour reproducible
(a frozen decision — reconciliation and risk computations must be replayable) and makes tests
deterministic via :class:`FixedClock`.

All times are timezone-aware and normalized to UTC. Formatting to a local timezone (IST for
display) happens at the presentation edge, never in domain logic.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    """A source of the current time. Inject this instead of calling ``datetime.now()``."""

    def now(self) -> datetime:
        """Return the current instant as a timezone-aware UTC datetime."""
        ...


class SystemClock:
    """Production clock backed by the operating system wall clock (UTC)."""

    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    def today(self) -> date:
        return self.now().date()


class FixedClock:
    """Deterministic clock for tests. Returns a fixed instant until advanced.

    Example::

        clock = FixedClock(datetime(2026, 4, 1, tzinfo=timezone.utc))
        clock.now()          # -> 2026-04-01 00:00:00+00:00
        clock.tick(seconds=90)
        clock.now()          # -> 2026-04-01 00:01:30+00:00
    """

    def __init__(self, instant: datetime) -> None:
        if instant.tzinfo is None:
            raise ValueError("FixedClock requires a timezone-aware datetime")
        self._instant = instant.astimezone(timezone.utc)

    def now(self) -> datetime:
        return self._instant

    def today(self) -> date:
        return self._instant.date()

    def set(self, instant: datetime) -> None:
        if instant.tzinfo is None:
            raise ValueError("FixedClock requires a timezone-aware datetime")
        self._instant = instant.astimezone(timezone.utc)

    def tick(self, *, seconds: float = 0, minutes: float = 0, hours: float = 0,
             days: float = 0) -> None:
        self._instant = self._instant + timedelta(
            seconds=seconds, minutes=minutes, hours=hours, days=days
        )

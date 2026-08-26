"""Injectable clock. See :mod:`app.platform.clock.clock`."""

from app.platform.clock.clock import Clock, FixedClock, SystemClock

__all__ = ["Clock", "FixedClock", "SystemClock"]

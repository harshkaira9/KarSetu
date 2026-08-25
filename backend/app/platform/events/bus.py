"""A minimal synchronous, in-process event bus.

Feature modules publish domain events; other in-process components subscribe. This is a
foundation only — there is no async delivery, persistence, or cross-process queue in P0 (that
arrives with the worker/job framework in a later phase). Delivery is synchronous and ordered;
handler exceptions propagate to the publisher so failures are never silently swallowed.

Pure module (stdlib only) so it is unit-testable without any infrastructure.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from app.platform.clock import Clock, SystemClock
from app.platform.ids import new_correlation_id


@dataclass(frozen=True, kw_only=True)
class DomainEvent:
    """Base class for in-process domain events.

    Subclasses add their own fields. ``kw_only`` keeps subclassing ergonomic even though the
    base carries defaulted metadata fields.
    """

    occurred_at: datetime
    correlation_id: str = field(default_factory=new_correlation_id)

    @property
    def name(self) -> str:
        return type(self).__name__


Handler = Callable[[DomainEvent], None]


class EventBus:
    """Registers handlers and dispatches events to them synchronously."""

    def __init__(self, clock: Clock | None = None) -> None:
        self._handlers: dict[type[DomainEvent], list[Handler]] = defaultdict(list)
        self._wildcard: list[Handler] = []
        self._clock = clock or SystemClock()

    def subscribe(self, event_type: type[DomainEvent], handler: Handler) -> None:
        """Register ``handler`` for ``event_type`` (and its subclasses)."""
        self._handlers[event_type].append(handler)

    def subscribe_all(self, handler: Handler) -> None:
        """Register ``handler`` for every event."""
        self._wildcard.append(handler)

    def publish(self, event: DomainEvent) -> None:
        """Dispatch ``event`` to all matching handlers, in registration order."""
        for handler in self._wildcard:
            handler(event)
        for event_type, handlers in self._handlers.items():
            if isinstance(event, event_type):
                for handler in handlers:
                    handler(event)

    def clear(self) -> None:
        """Remove all handlers (used by tests)."""
        self._handlers.clear()
        self._wildcard.clear()

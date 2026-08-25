"""In-process event bus. See :mod:`app.platform.events.bus`."""

from app.platform.events.bus import DomainEvent, EventBus, Handler

__all__ = ["DomainEvent", "EventBus", "Handler"]

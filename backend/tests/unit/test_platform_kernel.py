"""Unit tests for the pure platform kernel: clock, ids, errors, redaction, events, storage fake.

These have no external dependencies and run in every environment.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

import pytest

from app.platform.clock import Clock, FixedClock, SystemClock
from app.platform.errors import (
    InsufficientDataError,
    NotFoundError,
    ValidationError,
)
from app.platform.events import DomainEvent, EventBus
from app.platform.ids import new_correlation_id, new_uuid7
from app.platform.logging.redaction import REDACTED, redact_mapping
from app.platform.storage.base import ObjectNotFoundError, ObjectStore
from app.platform.storage.memory import InMemoryObjectStore

pytestmark = pytest.mark.unit


# -- clock ------------------------------------------------------------------------------------
def test_system_clock_is_utc_aware() -> None:
    now = SystemClock().now()
    assert now.tzinfo is not None
    assert now.utcoffset() == timezone.utc.utcoffset(None)
    assert isinstance(SystemClock(), Clock)  # runtime_checkable Protocol


def test_fixed_clock_now_set_and_tick() -> None:
    clock = FixedClock(datetime(2026, 4, 1, tzinfo=timezone.utc))
    assert clock.now() == datetime(2026, 4, 1, tzinfo=timezone.utc)
    clock.tick(seconds=90)
    assert clock.now() == datetime(2026, 4, 1, 0, 1, 30, tzinfo=timezone.utc)
    clock.set(datetime(2027, 1, 1, tzinfo=timezone.utc))
    assert clock.now().year == 2027


def test_fixed_clock_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        FixedClock(datetime(2026, 4, 1))


# -- ids --------------------------------------------------------------------------------------
def test_new_uuid7_is_version_7_and_unique() -> None:
    u = new_uuid7()
    assert isinstance(u, uuid.UUID)
    assert u.version == 7
    assert len({new_uuid7() for _ in range(1000)}) == 1000


def test_new_correlation_id_is_a_uuid_string() -> None:
    cid = new_correlation_id()
    assert uuid.UUID(cid)  # parses without error


# -- errors -----------------------------------------------------------------------------------
def test_validation_error_problem_shape() -> None:
    problem = ValidationError("bad input", details={"field": "email"}).to_problem()
    assert problem["status"] == 422
    assert problem["code"] == "validation_error"
    assert problem["detail"] == "bad input"
    assert problem["errors"] == {"field": "email"}


def test_not_found_status() -> None:
    assert NotFoundError().http_status == 404
    assert NotFoundError().code == "not_found"


def test_insufficient_data_is_first_class() -> None:
    err = InsufficientDataError(reasons=["GSTR-2B not imported"])
    assert err.http_status == 422
    assert err.reasons == ["GSTR-2B not imported"]
    assert err.to_problem()["errors"]["reasons"] == ["GSTR-2B not imported"]


# -- redaction --------------------------------------------------------------------------------
def test_redaction_masks_sensitive_keys_recursively() -> None:
    out = redact_mapping(
        {
            "password": "hunter2",
            "full_name": "Asha",
            "nested": {"api_key": "abc", "count": 3},
            "list": [{"session_token": "t"}, {"ok": 1}],
        }
    )
    assert out["password"] == REDACTED
    assert out["full_name"] == "Asha"
    assert out["nested"]["api_key"] == REDACTED
    assert out["nested"]["count"] == 3
    assert out["list"][0]["session_token"] == REDACTED
    assert out["list"][1]["ok"] == 1


# -- events -----------------------------------------------------------------------------------
@dataclass(frozen=True, kw_only=True)
class _SampleEvent(DomainEvent):
    payload: str = ""


def test_event_bus_dispatches_wildcard_then_typed_in_order() -> None:
    bus = EventBus()
    seen: list[tuple[str, str]] = []
    bus.subscribe_all(lambda e: seen.append(("all", e.name)))
    bus.subscribe(_SampleEvent, lambda e: seen.append(("typed", e.payload)))  # type: ignore[arg-type]

    bus.publish(_SampleEvent(occurred_at=datetime.now(timezone.utc), payload="p"))
    assert seen == [("all", "_SampleEvent"), ("typed", "p")]

    bus.clear()
    bus.publish(_SampleEvent(occurred_at=datetime.now(timezone.utc), payload="q"))
    assert seen == [("all", "_SampleEvent"), ("typed", "p")]  # unchanged after clear


# -- in-memory object store -------------------------------------------------------------------
def test_in_memory_object_store_roundtrip_and_missing() -> None:
    store = InMemoryObjectStore()
    assert isinstance(store, ObjectStore)  # structural conformance

    store.put_object("invoices/1.pdf", b"data", content_type="application/pdf")
    assert store.object_exists("invoices/1.pdf")
    assert store.get_object("invoices/1.pdf") == b"data"

    url = store.generate_presigned_url("invoices/1.pdf", expires_in=60, method="PUT")
    assert "invoices/1.pdf" in url and "PUT" in url and "60" in url

    store.delete_object("invoices/1.pdf")
    assert not store.object_exists("invoices/1.pdf")
    with pytest.raises(ObjectNotFoundError):
        store.get_object("invoices/1.pdf")

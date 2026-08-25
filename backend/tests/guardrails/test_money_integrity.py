"""Money-integrity guardrail.

The frozen money invariant: values are exact integer **paise**, floats never touch money, and the
value persists as an integer ``BIGINT`` (never a float column). The pure checks run everywhere;
the persistence round-trip requires PostgreSQL and is skipped without ``DATABASE_URL``.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.platform.ids import new_uuid7
from app.platform.money import INT64_MAX, Money, MoneyError
from app.platform.tenancy.context import PrincipalContext
from app.platform.tenancy.rls import apply_rls_guc
from app.platform.tenancy.sample_models import TenantScopedSample

pytestmark = pytest.mark.guardrail


# -- pure invariants (no external services) --------------------------------------------------
def test_money_rejects_float() -> None:
    with pytest.raises(MoneyError):
        Money(1.0)  # type: ignore[arg-type]
    with pytest.raises(MoneyError):
        Money.from_rupees(1234.56)  # type: ignore[arg-type]


def test_money_rejects_bool() -> None:
    with pytest.raises(MoneyError):
        Money(True)  # type: ignore[arg-type]


def test_money_rejects_overflow() -> None:
    with pytest.raises(MoneyError):
        Money(INT64_MAX + 1)


def test_from_rupees_rounds_half_up() -> None:
    assert Money.from_rupees("1234.56").paise == 123456
    assert Money.from_rupees("0.005").paise == 1  # round half up
    assert Money.from_rupees("0.004").paise == 0


def test_arithmetic_is_exact() -> None:
    assert (Money.from_paise(10) + Money.from_paise(5)).paise == 15
    assert (Money.from_paise(10) - Money.from_paise(5)).paise == 5
    assert (Money.from_paise(10) * 3).paise == 30


def test_money_multiplication_rejects_float() -> None:
    with pytest.raises(MoneyError):
        Money.from_paise(10) * 1.5  # type: ignore[operator]


# -- persistence round-trip (integer paise in a BIGINT) --------------------------------------
@pytest.mark.integration
def test_money_persists_as_integer_paise(session_factory: sessionmaker[Session]) -> None:
    org = new_uuid7()
    row_id = new_uuid7()
    principal = PrincipalContext(user_id=new_uuid7(), org_ids=(org,))

    def _write() -> None:
        session = session_factory()
        try:
            with session.begin():
                apply_rls_guc(session.connection(), principal)
                session.add(
                    TenantScopedSample(
                        id=row_id, org_id=org, label="amount", amount=Money.from_rupees("1234.56")
                    )
                )
        finally:
            session.close()

    _write()

    session = session_factory()
    try:
        with session.begin():
            apply_rls_guc(session.connection(), principal)
            obj = session.get(TenantScopedSample, row_id)
            assert obj is not None
            # Round-trips as a Money value object...
            assert isinstance(obj.amount, Money)
            assert obj.amount == Money.from_paise(123456)
            # ...backed by a plain integer column (paise), never a float.
            raw = session.execute(
                text("SELECT amount FROM tenant_samples WHERE id = :i"), {"i": row_id}
            ).scalar_one()
            assert raw == 123456
            assert isinstance(raw, int)
    finally:
        session.close()

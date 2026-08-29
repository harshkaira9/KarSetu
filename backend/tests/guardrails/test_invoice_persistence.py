"""Database guardrails for purchase-invoice tenancy isolation."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.auth.infra.tenancy_models import GSTRegistration, Organization
from app.ingestion.infra.models import Invoice
from app.platform.money import Money
from app.platform.tenancy.context import PrincipalContext
from app.platform.tenancy.rls import apply_rls_guc
from tests.conftest import RLS_TEST_ROLE

pytestmark = [pytest.mark.integration, pytest.mark.guardrail]


@contextmanager
def _rls_session(
    session_factory: sessionmaker[Session], principal: PrincipalContext | None
) -> Iterator[Session]:
    session = session_factory()
    try:
        with session.begin():
            connection = session.connection()
            if principal is not None:
                apply_rls_guc(connection, principal)
            connection.execute(text(f"SET LOCAL ROLE {RLS_TEST_ROLE}"))
            yield session
    finally:
        session.close()


def _seed_invoice(
    session_factory: sessionmaker[Session],
    principal: PrincipalContext,
    org_id: uuid.UUID,
    gstin: str,
) -> None:
    with _rls_session(session_factory, principal) as session:
        organization = Organization(id=org_id, legal_name=f"Organization {org_id}")
        registration = GSTRegistration(organization=organization, gstin=gstin)
        session.add(
            Invoice(
                organization=organization,
                gst_registration=registration,
                period="2026-08",
                supplier_gstin="27ABCDE1234F1Z5",
                invoice_number="INV-001",
                canonical_invoice_number="INV001",
                invoice_date=date(2026, 8, 1),
                taxable_value_paise=Money.from_paise(10_000),
                igst_paise=Money.zero(),
                cgst_paise=Money.from_paise(900),
                sgst_paise=Money.from_paise(900),
                cess_paise=Money.zero(),
            )
        )


def test_invoice_rls_hides_other_organizations(
    session_factory: sessionmaker[Session],
) -> None:
    org_a = uuid.uuid4()
    org_b = uuid.uuid4()
    principal_a = PrincipalContext(user_id=uuid.uuid4(), org_ids=(org_a,))
    principal_b = PrincipalContext(user_id=uuid.uuid4(), org_ids=(org_b,))

    _seed_invoice(session_factory, principal_a, org_a, "27ABCDE1234F1Z5")
    _seed_invoice(session_factory, principal_b, org_b, "29ABCDE1234F1Z5")

    with _rls_session(session_factory, principal_a) as session:
        invoices = session.scalars(select(Invoice)).all()

    assert {invoice.org_id for invoice in invoices} == {org_a}


def test_invoice_rls_is_default_deny_without_scope(
    session_factory: sessionmaker[Session],
) -> None:
    org_id = uuid.uuid4()
    principal = PrincipalContext(user_id=uuid.uuid4(), org_ids=(org_id,))
    _seed_invoice(session_factory, principal, org_id, "27ABCDE1234F1Z5")

    with _rls_session(session_factory, principal=None) as session:
        invoices = session.scalars(select(Invoice)).all()

    assert invoices == []

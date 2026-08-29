"""Integration guardrails for P1 organization tenancy persistence."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.auth.domain.rbac import Role
from app.auth.infra.models import User
from app.auth.infra.tenancy_models import GSTRegistration, Organization, OrganizationMembership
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


def _create_user(session_factory: sessionmaker[Session]) -> uuid.UUID:
    session = session_factory()
    try:
        with session.begin():
            user = User(email="member@example.com", password_hash="not-a-real-password-hash")
            session.add(user)
            session.flush()
            return user.id
    finally:
        session.close()


def test_membership_and_gst_registration_constraints(
    session_factory: sessionmaker[Session],
) -> None:
    org_id = uuid.uuid4()
    user_id = _create_user(session_factory)
    principal = PrincipalContext(user_id=user_id, org_ids=(org_id,))

    with _rls_session(session_factory, principal) as session:
        organization = Organization(id=org_id, legal_name="Example Private Limited")
        session.add(organization)
        session.add(
            OrganizationMembership(
                organization=organization,
                user_id=user_id,
                role=Role.ADMIN.value,
            )
        )
        session.add(GSTRegistration(organization=organization, gstin="27ABCDE1234F1Z5"))
        session.flush()

        with session.begin_nested(), pytest.raises(IntegrityError):
            session.add(
                OrganizationMembership(
                    organization=organization,
                    user_id=user_id,
                    role=Role.MEMBER.value,
                )
            )
            session.flush()


def test_gstin_cannot_repeat_within_organization(session_factory: sessionmaker[Session]) -> None:
    org_id = uuid.uuid4()
    principal = PrincipalContext(user_id=uuid.uuid4(), org_ids=(org_id,))

    with _rls_session(session_factory, principal) as session:
        organization = Organization(id=org_id, legal_name="Example Private Limited")
        session.add(organization)
        session.add(GSTRegistration(organization=organization, gstin="27ABCDE1234F1Z5"))
        session.flush()

        with session.begin_nested(), pytest.raises(IntegrityError):
            session.add(GSTRegistration(organization=organization, gstin="27ABCDE1234F1Z5"))
            session.flush()


def test_gst_registration_rls_hides_other_organizations(
    session_factory: sessionmaker[Session],
) -> None:
    org_a = uuid.uuid4()
    org_b = uuid.uuid4()
    principal_a = PrincipalContext(user_id=uuid.uuid4(), org_ids=(org_a,))
    principal_b = PrincipalContext(user_id=uuid.uuid4(), org_ids=(org_b,))

    for org_id, principal, gstin in (
        (org_a, principal_a, "27ABCDE1234F1Z5"),
        (org_b, principal_b, "29ABCDE1234F1Z5"),
    ):
        with _rls_session(session_factory, principal) as session:
            organization = Organization(id=org_id, legal_name=f"Organization {org_id}")
            session.add(organization)
            session.add(GSTRegistration(organization=organization, gstin=gstin))

    with _rls_session(session_factory, principal_a) as session:
        registrations = session.scalars(select(GSTRegistration)).all()

    assert {registration.org_id for registration in registrations} == {org_a}

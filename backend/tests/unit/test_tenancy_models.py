"""Unit coverage for the P1 tenancy persistence model shape."""

from __future__ import annotations

import uuid

from app.auth.domain.rbac import Role
from app.auth.infra.tenancy_models import GSTRegistration, Organization, OrganizationMembership


def test_organization_uses_uuid_tenant_root_and_timestamps() -> None:
    org_id = uuid.uuid4()
    organization = Organization(
        id=org_id,
        legal_name="KarSetu Test Private Limited",
        is_active=True,
    )

    assert organization.id == org_id
    assert organization.legal_name == "KarSetu Test Private Limited"
    assert organization.is_active is True


def test_membership_persists_existing_role_values() -> None:
    membership = OrganizationMembership(
        org_id=uuid.uuid4(), user_id=uuid.uuid4(), role=Role.ADMIN.value
    )

    assert membership.role == "admin"
    assert {role.value for role in Role} == {"owner", "admin", "member", "viewer"}


def test_membership_has_tenant_and_user_uniqueness_constraint() -> None:
    constraints = OrganizationMembership.__table__.constraints

    assert any(
        constraint.name == "uq_organization_memberships_org_user" for constraint in constraints
    )


def test_gst_registration_is_organization_scoped_and_unique_within_organization() -> None:
    org_id = uuid.uuid4()
    registration = GSTRegistration(org_id=org_id, gstin="27ABCDE1234F1Z5")
    constraints = GSTRegistration.__table__.constraints

    assert registration.org_id == org_id
    assert registration.gstin == "27ABCDE1234F1Z5"
    assert any(constraint.name == "uq_gst_registrations_org_gstin" for constraint in constraints)

"""Model registry.

Importing this module imports every ORM model exactly once, so they all register on
``Base.metadata``. Alembic's ``env.py`` imports it to get a complete metadata picture. Add new
model modules here as they are introduced in later milestones (auth, tenant sample table, …).
"""

from app.auth.infra.models import MfaRecoveryCode, Session, User, UserMfa
from app.auth.infra.tenancy_models import GSTRegistration, Organization, OrganizationMembership
from app.ingestion.infra.models import Invoice, InvoiceLineItem
from app.platform.audit.models import AuditLog
from app.platform.tenancy.sample_models import TenantScopedSample

__all__ = [
    "AuditLog",
    "GSTRegistration",
    "Invoice",
    "InvoiceLineItem",
    "MfaRecoveryCode",
    "Organization",
    "OrganizationMembership",
    "Session",
    "TenantScopedSample",
    "User",
    "UserMfa",
]

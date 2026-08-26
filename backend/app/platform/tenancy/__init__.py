"""Tenant isolation primitives: principal context + PostgreSQL RLS glue."""

from app.platform.tenancy.context import (
    PrincipalContext,
    clear_principal,
    get_principal,
    require_principal,
    reset_principal,
    set_principal,
)
from app.platform.tenancy.rls import ORG_IDS_GUC, USER_ID_GUC, apply_rls_guc, clear_rls_guc

__all__ = [
    "ORG_IDS_GUC",
    "USER_ID_GUC",
    "PrincipalContext",
    "apply_rls_guc",
    "clear_principal",
    "clear_rls_guc",
    "get_principal",
    "require_principal",
    "reset_principal",
    "set_principal",
]

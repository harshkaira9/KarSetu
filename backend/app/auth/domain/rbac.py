"""Role-based access control foundation.

A small, explicit permission set and a role→permissions matrix. This is the *foundation* only:
in P0 a user has a single role; per-organization membership and role assignment arrive in P1 and
can reuse this matrix unchanged.

Enum values are the stable, persisted string representations. We use a plain ``Enum`` (not
``StrEnum``) so the module imports on Python 3.10+ and comparisons stay explicit (compare enum
members, persist ``.value``).
"""

from __future__ import annotations

from enum import Enum


class Permission(Enum):
    """Fine-grained capabilities checked at authorization points."""

    USER_READ = "user:read"
    USER_MANAGE = "user:manage"
    ORG_READ = "org:read"
    ORG_MANAGE = "org:manage"
    AUDIT_READ = "audit:read"
    # Placeholder for later-phase surfaces; kept minimal so the matrix is meaningful now.
    RECON_READ = "recon:read"


class Role(Enum):
    """Coarse roles. ``OWNER`` implies every permission."""

    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.OWNER: frozenset(Permission),
    Role.ADMIN: frozenset(
        {
            Permission.USER_READ,
            Permission.USER_MANAGE,
            Permission.ORG_READ,
            Permission.ORG_MANAGE,
            Permission.AUDIT_READ,
            Permission.RECON_READ,
        }
    ),
    Role.MEMBER: frozenset(
        {Permission.USER_READ, Permission.ORG_READ, Permission.RECON_READ}
    ),
    Role.VIEWER: frozenset({Permission.USER_READ, Permission.ORG_READ}),
}


def permissions_for(role: Role) -> frozenset[Permission]:
    """Return the permission set granted by ``role``."""
    return ROLE_PERMISSIONS.get(role, frozenset())


def has_permission(role: Role, permission: Permission) -> bool:
    """Return True if ``role`` grants ``permission``."""
    return permission in permissions_for(role)

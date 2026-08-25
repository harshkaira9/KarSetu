"""PostgreSQL Row-Level Security (RLS) glue.

Defence-in-depth: application repositories scope by ``org_id`` AND the database enforces the
same boundary via RLS policies. This module pushes the active principal into transaction-local
PostgreSQL session settings that those policies read.

We use ``set_config(key, value, is_local => true)`` which is equivalent to ``SET LOCAL``: the
setting lasts only until the end of the current transaction. That makes it safe on pooled
connections — there is no way for one request's scope to leak into the next, because the value
is discarded at COMMIT/ROLLBACK.

The migration that enables RLS defines policies of the form::

    USING (org_id::text = ANY (string_to_array(current_setting('app.current_org_ids', true), ',')))

``current_setting(..., true)`` returns NULL when unset, so an unscoped connection matches no
rows (default-deny) rather than erroring.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import text

from app.platform.tenancy.context import PrincipalContext

if TYPE_CHECKING:
    from sqlalchemy.engine import Connection

# PostgreSQL custom GUC names read by RLS policies. Must match the migration.
ORG_IDS_GUC = "app.current_org_ids"
USER_ID_GUC = "app.current_user_id"

_SET_CONFIG = text("SELECT set_config(:key, :value, true)")


def apply_rls_guc(connection: "Connection", principal: PrincipalContext) -> None:
    """Push the principal into transaction-local session settings.

    Must be called inside an open transaction (``is_local => true`` requires one). The values
    are automatically cleared when the transaction ends.
    """
    connection.execute(_SET_CONFIG, {"key": ORG_IDS_GUC, "value": principal.org_ids_csv})
    connection.execute(
        _SET_CONFIG,
        {"key": USER_ID_GUC, "value": str(principal.user_id) if principal.user_id else ""},
    )


def clear_rls_guc(connection: "Connection") -> None:
    """Explicitly blank the settings. Rarely needed — ``SET LOCAL`` resets at transaction end —
    but useful for tests that reuse a connection across logical scopes."""
    connection.execute(_SET_CONFIG, {"key": ORG_IDS_GUC, "value": ""})
    connection.execute(_SET_CONFIG, {"key": USER_ID_GUC, "value": ""})

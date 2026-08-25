"""Pure auth domain logic.

Deliberately free of framework/infra imports so it can be unit-tested in isolation and so the
import-linter can enforce that the domain never depends on FastAPI, SQLAlchemy, Redis, etc.
Import submodules directly (e.g. ``from app.auth.domain.rbac import Role``) — this package
``__init__`` stays import-light on purpose.
"""

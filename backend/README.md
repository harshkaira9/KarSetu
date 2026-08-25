# KarSetu backend

Python + FastAPI **modular monolith**. Single codebase, two deployables (`api`, `worker`).

## Layout

```
app/
├── platform/     Shared kernel (dependency root): money, ids, clock, config,
│                 tenancy, db, events, audit, errors, logging.
├── auth/         Authentication foundation: identity, sessions, MFA, RBAC.
│   ├── router.py     api layer
│   ├── service.py    application layer
│   ├── domain/       pure layer (no framework/infra imports)
│   ├── repository.py infra layer
│   ├── schemas.py    pydantic models
│   └── enums.py      controlled vocabulary
└── main.py       Application factory + /v1 router mount.

alembic/          Forward-only migrations (no ORM auto-create).
tests/            unit · integration · e2e · guardrails · fixtures.
```

## Layering rule (enforced by import-linter)

`router (api) → service → domain (pure) → repository (infra)`, and `platform` is imported by
feature modules but never imports them. The `domain` layer imports no FastAPI/SQLAlchemy/Redis/
boto3 — it is pure Python.

## Commands

```bash
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload

ruff format . && ruff check . && mypy app && lint-imports && pytest
```

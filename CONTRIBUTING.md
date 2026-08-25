# Contributing to KarSetu

This document describes how to work in the KarSetu repository during **Phase P0 (Foundations)**.
It is deliberately strict: the invariants set up now (money safety, tenant isolation,
auditability, reproducibility, module boundaries) are load-bearing for every later phase.

## Ground rules

1. **Do not change frozen architecture decisions** (`docs/TECHNICAL_ARCHITECTURE_V1.md` §F)
   without explicit approval. These include: integer-paise money, deterministic reconciliation
   (later), four separate intelligence layers (later), tenant isolation via app-scoping + RLS,
   modular monolith (no microservices), and "AI is never authoritative for money/tax".
2. **No floating-point for money.** Ever. Money is `int` paise end to end. CI enforces this.
3. **No wall-clock reads.** Get the current time from the injected `Clock` so behaviour is
   reproducible and testable.
4. **Respect module boundaries.** `platform` is the dependency root. Within a module the layering
   is `router (api) → service → domain (pure) → repository (infra)`. The `domain` layer must not
   import FastAPI, SQLAlchemy, Redis, or any other framework/infra. `import-linter` enforces this.
5. **Every tenant-scoped table gets RLS** and an `org_id`. Never rely on application filtering alone.
6. **Security- and money-relevant actions must be audited** via the append-only audit writer.

## Repository layout

See `README.md`. In short: `backend/` (FastAPI modular monolith), `frontend/` (React SPA),
`infra/` (deploy/runbooks), `docs/` (approved architecture — read-only for implementation work).

Each backend module follows the same shape:

```
backend/app/<module>/
├── router.py        # api layer   — HTTP only, no business logic
├── service.py       # application layer — orchestration, transactions
├── domain/          # pure layer  — dataclasses + rules, zero framework imports
├── repository.py    # infra layer — persistence, talks to the DB
├── schemas.py       # pydantic request/response models
└── enums.py         # controlled vocabulary
```

## Local setup

```bash
cp .env.example .env
docker compose up --build              # postgres + redis + minio + api
docker compose exec api alembic upgrade head
```

Backend without Docker (requires a reachable Postgres + Redis):

```bash
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
export $(grep -v '^#' ../.env | xargs)  # or set env another way
alembic upgrade head
uvicorn app.main:app --reload
```

## Quality gates (run before every commit — CI runs the same)

Backend (from `backend/`):

```bash
ruff format .            # format
ruff check .             # lint
mypy app                 # strict type-check
lint-imports             # module-boundary enforcement
pytest                   # tests incl. guardrails
```

Frontend (from `frontend/`):

```bash
npm run lint
npm run typecheck
npm run build
npm run test
```

## Guardrail tests (release-blocking)

`backend/tests/guardrails/` holds suites that **must** pass for any change to merge:

- **money-integrity** — paise arithmetic is exact; no float in the money path.
- **tenant-isolation** — with ≥2 orgs, cross-org access is denied at both the application
  (base repository) and database (RLS) layers.
- **audit-immutability** — audit rows cannot be updated or deleted.

Determinism guardrails are stubbed for P0 and become active when engines land (P5+).

## Migrations

- Alembic only. **No ORM `create_all`/auto-create.** Migrations are **forward-only**.
- Money columns are `BigInteger` (paise). Enum-like columns use `CHECK` constraints.
- Tenant tables must: carry `org_id`, enable + `FORCE` RLS, and add the org-scoping policy.

## Commit conventions

Small, verifiable commits per logical milestone. Prefix with the area, e.g.
`platform(money): ...`, `auth(sessions): ...`, `infra(compose): ...`, `ci: ...`.

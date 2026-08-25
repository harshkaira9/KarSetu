# KarSetu

AI-assisted GST Input Tax Credit (ITC) reconciliation and risk-intelligence platform
for Indian MSMEs and Chartered Accountant firms.

Product spine: **Invoice → Reconciliation → ITC Risk → Recommended Action → Resolution.**

> **Status: Phase P0 — Foundations.**
> This repository currently contains only the platform foundation: the modular-monolith
> skeleton, the platform kernel (money, ids, clock, config, tenancy, db, events, audit,
> errors, logging), authentication foundation, tenant isolation (application org-scoping +
> PostgreSQL Row-Level Security), append-only audit, and the frontend shell.
> **No GST business logic, reconciliation, ITC/risk engines, or AI/ML exists yet** — those
> arrive in later phases (P1+). See `docs/TECHNICAL_ARCHITECTURE_V1.md` §E for the phase plan.

## Repository layout

```
karsetu/
├── backend/                 Python + FastAPI modular monolith (single codebase, two deployables)
│   ├── app/
│   │   ├── platform/        Shared kernel — the dependency root every module builds on
│   │   ├── auth/            Authentication foundation (identity, sessions, MFA, RBAC)
│   │   └── main.py          Application factory + /v1 router mount
│   ├── alembic/             Forward-only database migrations (no ORM auto-create)
│   ├── tests/               unit · integration · e2e · guardrails · fixtures
│   └── pyproject.toml       Pinned dependencies + tool config (ruff, mypy, pytest)
├── frontend/                React + TypeScript + Vite + Tailwind + shadcn/ui SPA
├── infra/                   Deploy notes, runbooks, and (later) versioned rulesets
├── docker-compose.yml       Local dev stack: api · worker(stub) · postgres · redis · minio
├── .env.example             Every required environment key (placeholders only — no secrets)
└── docs/                    Approved architecture documents (source of truth — do not edit here)
```

## Architecture invariants (frozen — see `docs/TECHNICAL_ARCHITECTURE_V1.md` §F)

These hold from day one and are enforced by tests, database constraints, and CI:

- **Money is integer paise** (64-bit `BIGINT`). No floating-point ever touches money.
- **Tenant isolation is defence-in-depth**: application org-scoping *and* PostgreSQL RLS.
- **Auditability**: security- and money-relevant events are written to an append-only log.
- **Reproducibility**: no code reads the wall clock directly — time comes from an injected clock.
- **Module boundaries**: `platform` is the dependency root; layering is
  `api → service → domain → infrastructure`; the domain layer imports no framework/infra code.
  Enforced by `import-linter` in CI.
- **AI/ML is never authoritative** for tax, reconciliation, ITC, or money (no AI in P0).

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) + Docker Compose v2
- Python 3.11+ (for running the backend / tests outside Docker)
- Node.js 20+ and npm (for the frontend)

## Quick start (local development)

```bash
# 1. Copy the environment template and fill in local values
cp .env.example .env

# 2. Bring up the full local stack (Postgres, Redis, MinIO, API)
docker compose up --build

# 3. Apply database migrations (in another terminal)
docker compose exec api alembic upgrade head

# 4. Health checks
curl http://localhost:8000/v1/health     # liveness
curl http://localhost:8000/v1/ready       # readiness (checks Postgres + Redis)

# 5. Frontend
cd frontend
npm install
npm run dev
```

## Running the checks

```bash
# Backend (from backend/)
ruff check . && ruff format --check .      # lint + format
mypy app                                    # strict type-check
lint-imports                                # module-boundary enforcement (import-linter)
pytest                                      # full suite incl. guardrails
pytest -m guardrail                         # release-blocking guardrails only

# Frontend (from frontend/)
npm run lint && npm run typecheck && npm run build
npm run test                                # MoneyValue unit test
```

The **money-integrity** and **tenant-isolation** guardrail suites are release-blocking:
a failure in either fails CI. See `backend/tests/guardrails/`.

## Documentation

- `docs/PRODUCT_SPEC.md` — product specification (V2)
- `docs/UX_ARCHITECTURE_V1.md` — UX / information architecture
- `docs/TECHNICAL_ARCHITECTURE_V1.md` — technical architecture (authoritative for engineering)

These are the approved source-of-truth documents and are not modified by implementation work.

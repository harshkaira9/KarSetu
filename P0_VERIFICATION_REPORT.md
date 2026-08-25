# KarSetu — P0 (Foundations) Verification Report

**Date:** 2026-08-23
**Scope:** Phase P0 — foundational platform only. No GST business logic (reconciliation, GSTR‑2B/IMS ingestion, ITC calculation, risk/supplier intelligence, reports, AI/ML, live GSTN/GSP) is in scope for P0, and none has been added.
**Repository:** `C:\PROJECTS\karsetu` (nothing committed or pushed — per instruction).

---

## Verification method & limits (read this first)

This report distinguishes **what was actually executed** from **what is wired to run but was not executed here**. That distinction is the whole point of the report, so it is stated up front rather than buried.

This build environment is **offline**: it has **no network** (so `pip install` / `npm install` are blocked), **no Docker**, and **no PostgreSQL/Redis**. Therefore the dynamic gates that need installed dependencies or live services — `pytest`, `mypy`, `ruff`, `lint-imports`, `pip-audit`, and the frontend `tsc`/`vite`/`vitest`/`eslint` — **were NOT run in this environment.** They are fully wired into CI (`.github/workflows/ci.yml`) and will execute on the first push/PR (or locally with Docker + dependencies installed).

What **was** executed here is everything verifiable without a network or services:

| Executed in this environment | Result |
| --- | --- |
| `python -m py_compile` on all 77 backend `.py` files | **0 syntax errors** |
| AST reproduction of the "domain layer is pure" contract (12 pure‑layer files) | **0 violations** |
| Existence of every module named in the import‑linter contracts | **all present** |
| DDL inspection of migrations (money type, RLS, audit triggers) | **invariants present** |
| Frontend import‑graph resolution (23 files / 54 imports) | **0 broken, 0 missing deps** |
| Money formatter logic ported to Node and exercised | **all cases correct** |
| `ci.yml` YAML parse + npm‑script existence | **valid; all scripts present** |
| Git integrity check on the three protected docs | **content intact, not modified** |

**Bottom line:** the code is structurally sound and internally consistent, and the release‑blocking invariants exist in the source/DDL. Their *dynamic* proof (tests actually passing against real Postgres) is defined and ready in CI but **has not yet been observed green**. Do not treat P0 as "verified passing" until CI runs.

---

## 1. Files changed / created

**Created in this (continuation) session:**

- `frontend/src/test/setup.ts` — Vitest global setup (jest‑dom matchers; referenced by `vite.config.ts`).
- `frontend/src/test/money.test.ts` — `formatPaise` unit tests (Indian grouping, negatives, symbol toggle, bigint, float rejection).
- `frontend/src/test/money-value.test.tsx` — `MoneyValue` render tests (formatted text + raw `data-paise`).
- `frontend/README.md` — frontend setup, scripts, layout, conventions.
- `.github/workflows/ci.yml` — CI: backend gates + tests, dependency scan, frontend gates + tests.
- `P0_VERIFICATION_REPORT.md` — this report.

**P0 repository census** (tracked + untracked, excluding `.venv/`, `node_modules/`): **128 files** — 84 backend, 31 frontend, 3 infra (runbook/deploy/ruleset READMEs), 3 docs, plus root config (`docker-compose.yml`, `README.md`, `CONTRIBUTING.md`, `.gitignore`, `.editorconfig`, `.env.example`, `.github/`). The bulk of these were created in prior sessions; this session added the six files above.

**Protected docs — NOT modified** (see §10 for the git "M" explanation): `docs/PRODUCT_SPEC.md`, `docs/UX_ARCHITECTURE_V1.md`, `docs/TECHNICAL_ARCHITECTURE_V1.md`.

## 2. Commands (canonical gate surface)

The command surface below is the contract CI enforces. Backend commands run from `backend/`, frontend from `frontend/`.

**Backend**

```
ruff check .                 # lint (E,F,I,UP,B,C4,SIM,RUF,ASYNC,S,PL)
ruff format --check .        # formatting
mypy app                     # strict static typing
lint-imports                 # module-boundary contracts (import-linter)
alembic upgrade head         # apply migrations
pytest -m guardrail          # release-blocking invariants (fast signal)
pytest --cov=app             # full suite (unit · integration · e2e · guardrails)
pip-audit --skip-editable    # dependency vulnerability scan
```

**Frontend**

```
npm install                  # (no lockfile yet — see §10)
npm run lint                 # eslint .
npm run typecheck            # tsc -b (strict)
npm run build                # tsc -b && vite build
npm run test                 # vitest run
```

Executed here: `py_compile`, AST/import‑graph/DDL checks, YAML parse, Node money‑logic port (see §"method & limits"). The commands above were **not** executed here (offline); they run in CI.

## 3. Tests + results

Four tiers exist, with markers registered in `pyproject.toml` (`--strict-markers`) and `filterwarnings = ["error::DeprecationWarning"]`:

- **unit** — `tests/unit/test_platform_kernel.py`, `tests/unit/test_auth_domain.py`. Pure; run everywhere (including offline).
- **integration** — DB‑backed; **skip automatically when `DATABASE_URL` is unset**, so a machine without Postgres still gets a green unit‑only run. CI sets `DATABASE_URL` and runs them.
- **e2e** — `tests/e2e/test_auth_flow.py` drives the real app (`create_app()`) via `TestClient`: register → login (cookie) → `/me` → logout → `/me` 401; plus wrong‑password 401, missing‑session 401, duplicate‑registration 409, weak‑password 422. Error codes/statuses were matched against the actual router/schemas/error classes.
- **guardrail** — the three release‑blocking suites (§5–§7), marked `guardrail` (+`integration` where DB‑backed).

**Schema under test is built by running the real Alembic migrations** (not `metadata.create_all`), so RLS policies, triggers, and constraints are actually exercised.

**Result status:** static checks passed (§method). **Dynamic pytest run: pending CI** — not yet observed. This is the single most important caveat in this report.

## 4. Docker services + health

`docker-compose.yml` (Compose v2, project `karsetu`) — structurally validated (well‑formed; healthchecks and dependency gates defined). It was **not** started here (no Docker in this environment).

| Service | Image | Health / readiness |
| --- | --- | --- |
| `postgres` | `postgres:16-alpine` | `pg_isready -U karsetu -d karsetu` (5s/3s/×20) |
| `redis` | `redis:7-alpine` | `redis-cli ping` (5s/3s/×20); persistence disabled (cache‑only) |
| `minio` | `minio/minio:latest` | S3 `:9000`, console `:9001` (local/dev/test only — never prod) |
| `createbuckets` | `minio/mc:latest` | one‑shot bucket init; gates the API via `service_completed_successfully` |
| `api` | build `./backend` | `uvicorn app.main:app`; `depends_on` postgres+redis **healthy** and createbuckets **completed** |
| `worker` | build `./backend` | `python -m app.worker_stub` (deliberate P0 placeholder — no job framework yet) |

CI reproduces the data services it needs as **service containers** (`postgres:16-alpine`, `redis:7-alpine`) with equivalent healthchecks, and points the suite at them via `DATABASE_URL`/`REDIS_URL`.

## 5. Money‑integrity guardrail

**Invariant:** money is an integer number of **paise**; floats are never allowed; storage is `BIGINT`.

- **DDL:** `migrations/versions/0003_tenant_sample.py` → `amount BIGINT NOT NULL`, commented "Money is stored as integer paise in a BIGINT — never a float." No `FLOAT`/`REAL`/`DOUBLE`/`NUMERIC`/`MONEY` column types anywhere in the migrations.
- **Domain:** `app/platform/money/money.py` rejects `float` and `bool`, guards overflow, and `from_rupees` rounds half‑up to exact paise.
- **Tests** (`tests/guardrails/test_money_integrity.py`, `guardrail`): float/bool/overflow rejection, exact arithmetic, half‑up rounding (`"0.005"→1`, `"0.004"→0`), and an integration test asserting the persisted raw column is a Python `int` equal to `123456`.
- **Frontend parity:** `formatPaise` (the single render‑boundary formatter) was ported to Node and verified — `123456 → ₹1,234.56`, Indian grouping `9807654321 → ₹9,80,76,543.21`, `bigint` `900719925474099100n → ₹9,00,71,99,25,47,40,991.00`, negatives, `{symbol:false}`, and **`TypeError` on non‑integer input**.

## 6. Tenant‑isolation / RLS guardrail

**Invariant:** defence‑in‑depth — application org‑scoping **plus** PostgreSQL Row‑Level Security, default‑deny.

- **DDL:** `tenant_samples` has `ENABLE ROW LEVEL SECURITY` **and** `FORCE ROW LEVEL SECURITY`, with a policy whose predicate is default‑deny: an unset/empty `current_setting(...)` GUC matches **no** rows; otherwise `org_id` must be in the comma‑listed scope.
- **Critical correctness point** (also recorded in project memory): a PostgreSQL **superuser bypasses RLS even with `FORCE`.** The tests therefore run under `SET LOCAL ROLE karsetu_rls_test` (a dedicated **non‑superuser** role the fixture creates), mirroring the least‑privilege runtime role. This is what makes the isolation assertions meaningful rather than vacuously green. **The production runtime DB role must likewise be non‑superuser**, or RLS is silently bypassed.
- **Tests** (`tests/guardrails/test_tenant_isolation.py`, `integration+guardrail`): read isolation (org A sees only A), cross‑tenant INSERT blocked (`row-level security` error), default‑deny with no scope (count 0), plus repository‑layer read isolation and out‑of‑scope write rejection (`TenantScopeError`).

## 7. Audit immutability

**Invariant:** `audit_logs` is append‑only at the database.

- **DDL:** `migrations/versions/0001_baseline.py` defines a trigger function that `RAISE EXCEPTION 'audit_logs is append-only; % is not permitted', TG_OP`, wired as `audit_logs_no_update BEFORE UPDATE` and `audit_logs_no_delete BEFORE DELETE`. INSERT remains allowed.
- **Tests** (`tests/guardrails/test_audit_immutable.py`, `integration+guardrail`): INSERT allowed; UPDATE rejected; DELETE rejected (both assert `append-only` in the error).

## 8. Import‑linter (module boundaries)

Four contracts in `pyproject.toml`:

1. Top‑level layering: `app.api → app.auth → app.platform` (platform is the dependency root).
2. Within auth: `router → service → infra → domain`.
3. Domain purity: `app.auth.domain`, `app.platform.{money,ids,clock}` must not import `fastapi`, `starlette`, `sqlalchemy`, `alembic`, `redis`, `boto3`, `psycopg`.
4. `app.auth.domain` must not import the api/router/deps/schemas/service/infra layers.

**Verified here:** every module named in the contracts exists; contract 3 was independently re‑checked by AST (12 pure‑layer files, **0 forbidden imports**). The full `lint-imports` run (which resolves the entire import graph) executes in CI.

## 9. Frontend build / typecheck

- **Stack:** Vite + React 18 + TypeScript (strict) + Tailwind/shadcn + Radix; TanStack Query; React Router; React Hook Form + Zod; Vitest + Testing Library.
- **Two‑altitude shell** (`UX_ARCHITECTURE_V1 §1`): `/login` public; `/` practice altitude (Practice Cockpit); `/clients/:clientId` client altitude (context bar with client + GST period + "Data as of" + SIMULATED‑MVP marker); everything except `/login` behind `RequireAuth`. Cookie‑session auth via `credentials:"include"`.
- **Money at the boundary:** `MoneyValue` is the single render path — tabular, right‑aligned, formatted from integer paise, raw value in `data-paise` and tooltip.
- **Verified here:** import graph resolves cleanly (**23 files / 54 imports / 0 broken / 0 missing deps**), including the `@/index.css` side‑effect import (typechecks because `vite/client` is referenced in `src/vite-env.d.ts` and `noUncheckedSideEffectImports` is on); strict `tsconfig.app.json` with `vitest/globals` types covers `src/test/`.
- **Not run here (offline):** `tsc`, `vite build`, `vitest`, `eslint` — all execute in CI.

## 10. Remaining P0 issues / follow‑ups

1. **Dynamic gates not yet observed green.** The whole of §2's command surface (backend tests/lint/types/imports/audit; frontend lint/type/build/test) has been **wired but not executed** in this offline environment. **Action:** trigger CI (or run locally with Docker + `pip install -e ".[dev]"` + `npm install`) and confirm green before treating P0 as done. This is the top priority.
2. **No committed lockfiles.** CI uses `pip install -e ".[dev]"` and `npm install` against version ranges (no network here to generate locks). **Action:** commit a hash‑pinned backend requirement lock (the `pyproject.toml` header already anticipates this) and a frontend `package-lock.json`, then switch CI to `npm ci` for reproducibility.
3. **Protected docs show as git `M` — content intact, not my edit.** `PRODUCT_SPEC.md` and `UX_ARCHITECTURE_V1.md` differ from `HEAD` only by line endings (whitespace‑insensitive diff is empty: 635/635 and 632/632 lines). `TECHNICAL_ARCHITECTURE_V1.md` was committed as a **0‑byte placeholder** and the working tree holds its full **145,616‑byte / 159‑heading** content, which pre‑existed this session. I did not modify any of the three. **Action (not taken — do‑not‑modify + do‑not‑commit):** add `.gitattributes` (`* text=auto eol=lf`) to stop CRLF churn, and make a real commit so the placeholder blob is replaced.
4. **Business logic intentionally absent.** GST rules, ingestion, IMS, reconciliation, ITC calc, risk/supplier engines, Action Center, reports, AI/ML, and live GSTN/GSP are **deferred beyond P0 by design** — their absence is correct, not a gap.
5. **`worker` is a deliberate stub.** `app.worker_stub` exists only to exercise the two‑deployable topology; the job/queue framework arrives in a later phase.
6. **Nothing committed or pushed** — per instruction. All work is saved to the working tree in `C:\PROJECTS\karsetu`.

---

### Appendix — reproduce the gates locally

```bash
# Backend (needs Docker for Postgres/Redis)
docker compose up -d postgres redis
cd backend && pip install -e ".[dev]"
export DATABASE_URL=postgresql+psycopg://karsetu:karsetu_local_pw@localhost:5432/karsetu
export REDIS_URL=redis://localhost:6379/0
ruff check . && ruff format --check . && mypy app && lint-imports
alembic upgrade head
pytest -m guardrail && pytest --cov=app
pip-audit --skip-editable

# Frontend
cd ../frontend && npm install
npm run lint && npm run typecheck && npm run build && npm run test
```

---

## Addendum — dynamic verification attempt (2026-08-23)

A deliberate attempt was made to run the full dynamic gate suite. **It could not be completed: the execution environment cannot obtain dependencies or run services.** The gates were therefore NOT executed and P0 is **not** dynamically verified. Probe results:

| Capability | Result |
| --- | --- |
| Docker | binary absent; daemon unavailable → cannot start `postgres:16` / `redis:7` |
| Local Postgres/Redis binaries | none installed (`pg_ctl`/`initdb`/`psql`/`redis-server` absent) |
| `apt-get` install of services | blocked — `sudo` cannot elevate ("no new privileges" flag set) |
| Network egress (PyPI) | blocked — proxy returns `403 Forbidden` → `pip install` impossible |
| Network egress (npm) | blocked — proxy returns `403 Forbidden` → `npm install` impossible |
| Python version | 3.10.12 only; backend `requires-python >= 3.11` (editable install would also be refused) |
| Offline caches / vendored wheelhouse / node_modules | none present |

**Consequently:** `ruff`, `ruff format`, `mypy`, `lint-imports`, `alembic upgrade head`, `pytest -m guardrail`, `pytest --cov`, `pip-audit`, and all five frontend gates = **NOT RUN (environment-blocked)**.

**Static verification re-run against current disk (these DID run and passed):** backend syntax compile (77 files, 0 errors); AST domain-purity (12 files, 0 forbidden imports); import-linter contract modules exist (12/12); money BIGINT + no float/numeric money types; RLS `ENABLE`+`FORCE`+`POLICY` present; audit `BEFORE UPDATE/DELETE` append-only triggers present; guardrail suites carry markers + `SET LOCAL ROLE` + `append-only` assertions; frontend import graph (23 files / 54 imports / 0 broken / 0 missing deps); money formatter logic (9/9 assertions via Node); `ci.yml` parses (3 jobs).

**Suite size (defined, not executed):** 42 backend tests (11 kernel unit, 11 auth-domain unit, 7 money guardrail, 5 tenant-isolation guardrail, 3 audit guardrail, 5 e2e) + 9 frontend = **51 tests**.

**Verdict:** static structure and invariants are sound, but per the P0 rule "do not claim P0 is verified if the dynamic tests have not actually passed," **P0 remains NOT verified** until the gates run green in an environment with Docker + network (CI, or a local machine — see appendix above).

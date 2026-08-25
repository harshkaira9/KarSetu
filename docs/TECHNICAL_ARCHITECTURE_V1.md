# KarSetu — Technical Architecture (V1)

**Prepared as:** technical architect.
**Purpose:** translate the approved product and UX into a practical, implementation-ready technical architecture that a **solo developer** can build as an MVP and that **Codex** can follow later. This is a **technical specification, not a coding task** — it contains no React, Python, or SQL implementation code, only structures, contracts, diagrams, and decisions.
**Companions (source of truth):** *PRODUCT_SPEC.md* (KarSetu Product Specification V2) and *UX_ARCHITECTURE_V1.md* (KarSetu UX Architecture V1). This document inherits their controlled vocabulary (ITC Lifecycle Status, Exposure buckets, Action Urgency, Supplier Reliability), their four-layer intelligence model, their entity list, and their phased plan, and turns them into buildable architecture.
**Date:** 2026-08-23

---

## How to read this document

- **Sections 1–40** follow your requested outline exactly, then **A–G** close with the consolidated recommendation, structure, module map, phase order, frozen decisions, and risks.
- **Every major decision uses a fixed four-part block** so trade-offs are explicit and never hidden:
  - **What** — the decision.
  - **Why** — the reason it serves KarSetu specifically (not generic best practice).
  - **Rejected** — the credible alternative(s) turned down, and why.
  - **Implications** — what this commits us to, including the costs.
- **Non-negotiable product constraints** (from PRODUCT_SPEC) are treated as architectural invariants and are restated where they bite. They are collected in **§F (do-not-change list)**:
  1. No LLM makes an authoritative GST/tax decision.
  2. Reconciliation is **deterministic and explainable**.
  3. Supplier intelligence starts as **transparent rules/statistics**; ML only when sufficient history exists.
  4. Every risk output has **explainable reasons**.
  5. **"Insufficient data" is a valid, first-class state.**
  6. Money is **integer minor units (paise)** end to end — never floating-point.
  7. **Tenant isolation** is designed from day one.
  8. **No microservices** without a specific justified need; no over-engineering for hypothetical scale.

---

# 1. Architecture principles

These principles are the tie-breakers. When two designs are otherwise comparable, the one that better satisfies the principle higher in this list wins.

**P1 — Correctness and explainability over cleverness.**
- **What:** every money figure and every risk output must be reproducible and traceable to its inputs, rules, and engine version.
- **Why:** KarSetu's product is *trust*, and its buyer (a CA) puts their professional name on the output. A confidently-wrong number is worse than a missing one.
- **Rejected:** "smart" heuristics or ML in the reconciliation/tax path that improve a metric but can't be explained. Rejected because unexplainable = unusable here.
- **Implications:** deterministic engines, versioned rulesets, stored reasons, and an audit trail are *load-bearing*, not nice-to-have.

**P2 — Deterministic core, assistive intelligence at the edges.**
- **What:** reconciliation, ITC status, exposure, urgency, and rules-based reliability are pure deterministic functions. ML and LLM sit *outside* this core as advisory/explanatory layers.
- **Why:** honours constraints 1–4; keeps the money path testable and defensible.
- **Rejected:** an "AI-first" architecture where a model orchestrates decisions. Rejected as untestable and legally dangerous.
- **Implications:** a hard, enforced boundary (see §40) between the deterministic package and the `ai` module.

**P3 — Modular monolith, one deployable.**
- **What:** a single FastAPI application, internally divided into modules with explicit boundaries; one database; background workers in the same codebase.
- **Why:** a solo developer needs the lowest operational surface that still enforces boundaries. Modules give us the *option* to split later without paying for distribution now.
- **Rejected:** microservices (operational overhead, distributed transactions, no scale need yet); a big-ball-of-mud monolith (no boundaries → unmaintainable).
- **Implications:** discipline lives in code review and import rules, not in network boundaries. §5 defines the boundaries precisely.

**P4 — Tenant isolation is a day-one invariant, defence in depth.**
- **What:** every tenant-owned row carries an org key; isolation is enforced both in the application (query scoping) **and** in the database (PostgreSQL Row-Level Security).
- **Why:** a CA firm holds *many clients'* financial data; a cross-tenant leak is existential. Constraint 7.
- **Rejected:** app-only scoping (one missed `WHERE` = breach); database-per-tenant (operationally impossible for a solo dev across hundreds of client GSTINs).
- **Implications:** a mandatory tenant-context middleware, RLS policies on every tenant table, and a dedicated isolation test suite that is release-blocking.

**P5 — Money is integer paise, everywhere, always.**
- **What:** all monetary values are 64-bit integers in paise (₹1 = 100). No floats touch money — not in the DB, not in the API, not in the engines.
- **Why:** floating-point rounding produces reconciliation mismatches that are *artifacts of the code*, destroying trust. Constraint 6.
- **Rejected:** `NUMERIC`/`Decimal` (better than float but invites accidental float coercion and is heavier for exact-equality matching); float (disqualified).
- **Implications:** a single money type/convention, integer arithmetic in engines, formatting-to-₹ only at the display edge, and lint/tests that forbid float money.

**P6 — Reproducibility by versioning.**
- **What:** every computed row (reconciliation result, status, exposure, urgency, reliability) stores the `engine_version` and `ruleset_version` that produced it.
- **Why:** GST rules change and our logic will evolve; a figure shown in August must be re-explainable in December exactly as it was computed.
- **Rejected:** recomputing on read (non-reproducible once rules change); no versioning (can't defend historical numbers).
- **Implications:** engines are pure functions of (inputs + versioned config); re-runs create new rows, never mutate old ones (§16).

**P7 — Build for the MVP's real load, not a hypothetical one.**
- **What:** target a solo-dev MVP serving small/mid CA practices (tens of firms, hundreds of GSTINs, ~hundreds–low-thousands of documents per GSTIN per month). Optimise for correctness and iteration speed, not throughput.
- **Why:** constraint 8; premature scale work steals time from PMF.
- **Rejected:** Kubernetes, sharding, event sourcing, CQRS, a read/write split — all deferred until a measured need (§39).
- **Implications:** one Postgres, one Redis, one app image, one worker image. A documented, unpanicked scale path (§39) rather than pre-built scale.

**P8 — Honesty is a system property.**
- **What:** the system must represent "not yet known," "imported by file, not live GSTN," and "verify with a CA" as explicit states in data and API, not gloss over them.
- **Why:** constraints 5 and the product's no-loss/verify-don't-assert discipline. The UX depends on these states existing in the backend.
- **Rejected:** defaulting unknowns to zero or a fabricated score. Rejected as a trust violation.
- **Implications:** `insufficient_data` enums, `data_source`/provenance fields, and confidence/coverage metadata are part of the schema, not an afterthought.

---

# 2. System architecture diagram

The whole system at a glance. One browser app, one API, one database, one cache/broker, one object store, one worker pool — plus clearly-fenced *future* integrations that are **not** in V1.

```
                          ┌───────────────────────────────────────────────┐
                          │                 BROWSER (SPA)                  │
                          │  React + TS + Vite + Tailwind + shadcn/ui      │
                          │  Practice Cockpit · Client Dashboard ·         │
                          │  Risk Center · Reconciliation · Invoice/       │
                          │  Supplier detail · Action Center · Reports ·   │
                          │  Onboarding/Import                             │
                          └───────────────────────┬───────────────────────┘
                                                  │  HTTPS / REST  /v1  (JSON, cookie-based session)
                                                  ▼
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│                              MODULAR MONOLITH  (FastAPI, Python)                             │
│                                                                                             │
│   ┌─────────── HTTP / API layer (routers, /v1) ───────────┐  ┌── cross-cutting ──────────┐ │
│   │  auth · orgs · ingestion · reconciliation · risk ·    │  │ tenant-context middleware │ │
│   │  suppliers · actions · reporting · notifications · ai  │  │ authz guard · error map · │ │
│   └───────────────────────────────────────────────────────┘  │ request logging · audit   │ │
│                              │  calls services (no cross-module DB reads)                   │ │
│   ┌────────────────────────── DOMAIN MODULES (services) ───────────────────────────────┐   │
│   │  auth  orgs  ingestion  normalization  reconciliation(engine)  risk(status/         │   │
│   │  exposure/urgency/reliability)  actions  reporting  notifications  ai(assistive)     │   │
│   └───────────────────────────────────────────────────────────────────────────────────┘   │
│                              │  repositories (tenant-scoped)                                │
│   ┌───────────────── shared platform (money, ids, config, events, audit) ──────────────┐   │
│   └───────────────────────────────────────────────────────────────────────────────────┘   │
└───────┬───────────────────────────┬──────────────────────────────┬─────────────────────────┘
        │ SQL (RLS on)               │ enqueue/results              │ get/put (signed URLs)
        ▼                            ▼                              ▼
┌───────────────┐          ┌───────────────────┐          ┌────────────────────────┐
│  PostgreSQL   │          │   Redis            │          │  Object storage        │
│  system of    │          │  broker + cache +  │          │  (S3-compatible via an │
│  record, RLS  │◀────────▶│  rate-limit + jobs │          │  abstraction; MinIO    │
│  integer paise│          │  state             │          │  in dev)               │
└───────────────┘          └─────────┬─────────┘          └────────────────────────┘
                                     │ picks up tasks
                                     ▼
                           ┌───────────────────────┐
                           │  Worker pool (same     │
                           │  codebase; Celery/RQ/  │
                           │  Dramatiq): ingestion   │
                           │  parse, reconciliation, │
                           │  risk compute, reports, │
                           │  notifications          │
                           └───────────────────────┘

   ┅┅┅ NOT IN V1 (fenced future integrations) ┅┅┅
   • GSP/GSTN + IMS + IRP live APIs   • WhatsApp/SMS provider   • grounded "Ask KarSetu" LLM
   • Email provider is the one external send in V1 (transactional deadline/job alerts)
```

**What.** A single application process (API) plus a worker process, sharing one codebase and one Postgres; Redis for brokering/caching; an object-storage abstraction for files; email as the only outbound integration in V1.

**Why.** This is the minimum viable production topology: it separates *interactive* work (API) from *heavy* work (workers) so a 1,240-document reconciliation never blocks a request, while keeping everything a solo dev can run, reason about, and deploy as two images.

**Rejected.** (a) Serverless functions per task — cold starts, local-dev friction, and harder tenant-context/RLS plumbing. (b) A separate "engine service" — premature; the engine is a pure library, best called in-process and on workers. (c) Doing heavy work inside request handlers — would violate the UX's async-with-progress contract.

**Implications.** We need a job system and a results/progress channel (§24), and the engine code must be importable by both the API and the workers (it lives in a shared domain package, not behind HTTP).

---

# 3. Frontend architecture

**Baseline accepted:** React + TypeScript + Vite + Tailwind + shadcn/ui (Radix primitives). These fit the UX's needs (dense tables, accessible components, fast dev) and are kept.

### 3.1 App shape — SPA, not SSR

- **What:** a client-rendered single-page app served as static assets, talking to the REST API.
- **Why:** KarSetu is an authenticated internal tool behind login — there is no SEO or first-paint-marketing need that would justify SSR. An SPA is simpler for a solo dev and matches the "app, not website" nature of the product.
- **Rejected:** Next.js/SSR (adds a Node server, hydration complexity, and a second backend runtime to operate — cost with no MVP benefit). Kept as a *later* option if a public/marketing surface appears.
- **Implications:** auth is cookie-based session (§8) rather than SSR tokens; routing is client-side; we ship a static bundle behind the same origin as the API (or via a thin static host + API subdomain).

### 3.2 Layout & the two-altitude IA

- **What:** a persistent **left rail** (primary sections) + a persistent **context bar** carrying the **Client** and **GST Period** selectors and the **data-as-of** stamp, exactly as UX §1 requires. Routes are organized by altitude:
  - Practice altitude: `/cockpit`, `/clients`, `/reports/practice`.
  - Client altitude: `/c/:orgId/:period/(dashboard|risk|reconciliation|invoice/:id|supplier/:id|actions|reports)`.
  - Setup: `/onboarding`, `/import/...`, `/settings/...`.
- **Why:** putting `orgId` and `period` in the URL makes client+period the ambient, shareable, refresh-safe context and structurally prevents the "acted on the wrong client/period" error class the UX calls out.
- **Rejected:** storing current client/period only in app state (lost on refresh, not shareable, easy to desync from what's on screen).
- **Implications:** a route-level guard resolves and validates `orgId`/`period`, loads the tenant context, and every client-altitude API call is parameterized by them.

### 3.3 Component strategy

- **What:** three layers — (1) **primitives** from shadcn/Radix (button, dialog, popover, table primitives) owned in-repo; (2) **KarSetu domain components** that encode the controlled vocabulary once and reuse everywhere: `StatusPill`, `UrgencyBadge`, `ReliabilityChip`, `ExposureBar` (the signature object), `MoneyValue`, `WhyPopover`, `ProvenanceTag`, `PeriodClientSelector`, `DataGrid`; (3) **screen compositions**.
- **Why:** the domain components are where trust and consistency live — one `MoneyValue` guarantees tabular, right-aligned, paise-exact display with the paise value in a tooltip; one `StatusPill` guarantees colour+icon+label (never colour alone). Encoding the vocabulary in components stops it drifting across nine screens.
- **Rejected:** using raw shadcn components ad hoc per screen (guarantees inconsistency and accessibility regressions); a heavyweight design-system package (over-engineering for a solo dev).
- **Implications:** a small, well-tested component library is an early investment (aligns with UX §2 visual language). `ExposureBar` and `MoneyValue` in particular get unit/visual tests.

### 3.4 Data-grid choice

- **What:** a headless table library (e.g. TanStack Table) wrapped in the `DataGrid` domain component, with **server-driven** sorting/filtering/pagination and virtualization.
- **Why:** the Risk Center, Reconciliation, and Cockpit are table-heavy over potentially thousands of rows; sorting/filtering must be authoritative on the server (the ranking logic is a product feature, not a client convenience) and virtualization keeps the DOM sane.
- **Rejected:** a full enterprise grid (AG Grid) — license/weight and pulls logic client-side; client-only filtering — can't scale or stay authoritative.
- **Implications:** list endpoints take a normalized query contract (filter, sort, cursor); the client never re-ranks money/risk itself.

### 3.5 Server-state, forms, and money on the client

- **What:** TanStack Query for server state (caching, background refresh, the context-bar "reload"); React Hook Form + Zod for forms (esp. import mapping); money handled as **integer paise** in a `Money` value object and only formatted at render — the client never does monetary arithmetic beyond summing integers it received.
- **Why:** mirrors P5 on the frontend; Query gives the UX's "data-as-of + reload" and optimistic action states cleanly; Zod validates the messy import step early.
- **Rejected:** Redux (unnecessary ceremony for mostly-server state); ad-hoc fetch/`useEffect` (cache/refresh/error handling reinvented per screen); formatting money as floats in JS (`0.1+0.2` class bugs).
- **Implications:** a shared `formatPaise`/`Money` util; API returns paise as integers (strings if > 2^53 risk, but paise fits comfortably in JS safe-int range for realistic amounts — documented).

### 3.6 Accessibility & aesthetic floor

- **What:** WCAG 2.1 AA (keyboard nav, visible focus, contrast, ARIA on the grid), colour never sole meaning carrier, reduced-motion respected — enforced via Radix primitives and a lint/test pass.
- **Why:** it's a professional compliance tool (UX §2.4/§12.1); accessibility is table stakes and cheap if built in, expensive if retrofitted.
- **Rejected:** deferring a11y to "later" — always more costly later.
- **Implications:** the primitive layer must stay accessible; visual tests assert contrast/roles on core components.

---

# 4. Backend architecture

**Baseline accepted:** Python + FastAPI. Kept — it is a strong fit for a typed REST API, async I/O for uploads/jobs enqueue, and a solo dev's productivity.

### 4.1 Layered shape inside the monolith

- **What:** four layers, strictly one-directional (outer depends on inner, never the reverse):
  1. **API layer** — FastAPI routers under `/v1`, request/response schemas (Pydantic), authn/authz guards, error mapping. Thin: no business logic.
  2. **Service layer** — use-cases per module (e.g. "run reconciliation for org+period", "recommend actions"). Owns transactions and orchestration.
  3. **Domain layer** — pure logic: the reconciliation engine, risk/status/exposure/urgency/reliability calculators, the money type, the controlled-vocabulary enums. **No I/O, no framework, no DB** — this is what makes the core deterministic and unit-testable.
  4. **Infrastructure layer** — repositories (SQL), object storage, queue, email, cache. Behind interfaces the services depend on.
- **Why:** the domain layer's purity is the mechanism that delivers "deterministic and explainable." If the engine can't touch the DB or the clock, it can only be a function of its inputs — which is exactly what P1/P6 require.
- **Rejected:** fat routers / "framework-coupled" services (fast to write, impossible to test deterministically, engine logic leaks into HTTP handlers); a full hexagonal/DDD ceremony everywhere (over-engineered for a solo MVP — we apply it *only* around the engine/risk core where it pays off).
- **Implications:** engines receive plain data structures and versioned config and return results + reasons; repositories convert DB rows ↔ domain objects; the clock, RNG, and IDs are injected so tests are reproducible.

### 4.2 Async vs sync

- **What:** API endpoints are async for I/O-bound work (DB, storage, enqueue). CPU-bound/long work (parsing, reconciliation, report generation) is **never** done in the request — it is enqueued to workers (§24).
- **Why:** keeps the API responsive and matches the UX's async-with-progress contract; a big reconciliation must not hold a worker thread or block the event loop.
- **Rejected:** running reconciliation synchronously in the request (timeouts, poor UX, head-of-line blocking); making the engine itself async (pointless — it's pure CPU; async adds nothing).
- **Implications:** engines are plain sync functions callable from workers; endpoints that trigger heavy work return a job handle (§24) and the UI polls/streams progress.

### 4.3 API style & contracts

- **What:** REST/JSON, resource-oriented, versioned at `/v1` (§32). Consistent envelopes: list endpoints share a pagination/filter/sort contract; errors share one problem-shape (§28); all money fields are integer paise with an explicit unit convention documented once.
- **Why:** REST is the requested baseline, is trivial for the SPA and for Codex to implement predictably, and needs no extra runtime.
- **Rejected:** GraphQL (schema/resolver/N+1 complexity a solo dev doesn't need; the client's needs are well-served by purpose-built endpoints); gRPC (browser friction, no benefit here).
- **Implications:** an OpenAPI spec is generated from the schemas and is the FE/BE contract; breaking changes require a new version (§32).

### 4.4 Validation & serialization

- **What:** Pydantic models validate every inbound payload and serialize every response; domain enums (statuses, urgency, mismatch codes, IMS statuses) are shared types used across API and DB mapping.
- **Why:** a compliance tool must reject malformed input loudly and early; shared enums keep the controlled vocabulary identical from DB → API → UI.
- **Rejected:** hand-rolled validation; stringly-typed statuses (drift and typos become production bugs).
- **Implications:** one canonical enum module is the single source of the vocabulary; DB check-constraints mirror it (§6).

---

# 5. Module boundaries

The monolith's discipline lives here. Modules are Python packages with **explicit public interfaces**; they may not reach into each other's database tables or internals.

### 5.1 The modules

```
platform/         shared kernel: Money(paise), IDs, clock, config, events,
                  audit API, error types, base repository, tenant-context.  (depended on by all)
auth/             identity, sessions, MFA, password/RBAC checks.
orgs/             firms, organizations, gst_registrations, memberships, hierarchy, RBAC scopes.
ingestion/        uploads, purchase-register import, GSTR-2B import, column mapping, validation.
normalization/    canonicalization of invoices/filing rows (pure).           (domain)
reconciliation/   the deterministic matching engine + result model.          (domain + service)
risk/             ITC status, exposure, urgency, supplier reliability.        (domain + service)
suppliers/        supplier registry + reliability persistence/history.
actions/          recommended actions, Action Center, resolution tracking, advisories.
reporting/        period/supplier/action reports, exports.
notifications/    in-app + email alerts.
ai/               assistive LLM layer (explanations, drafts). Fenced.        (edge only)
```

**What.** Each domain area is a package exposing a small service interface; the **engine and risk logic live in pure domain sub-packages** with no I/O.

**Why.** Clear seams let a solo dev change one area without breaking others, make tests targeted, and preserve the option to extract a module into a service *if* a real need appears (P3). The fenced `ai` module operationalizes constraint 1 — assistive AI can only depend on read models, never on the engines' internals or the write path.

**Rejected.** (a) Organizing by technical layer only (all routers together, all models together) — hides domain boundaries and encourages cross-domain coupling. (b) No boundaries at all — the "distributed monolith of one file" that becomes unmaintainable. (c) Splitting these into services now — network + data-consistency cost with zero scale benefit.

**Implications.** We enforce boundaries with an **import-linter** contract (see §D) in CI; violations fail the build. Cross-module needs go through published interfaces or domain events (§24), not direct table access.

### 5.2 The dependency rule

- **What:** dependencies point **inward and downward** only: API → service → domain → (interfaces) ← infrastructure; every domain module may depend on `platform` but not on sibling domain modules' internals. `risk` depends on `reconciliation` *outputs* (a published result model), not on its internals. `ai` depends only on read-model interfaces exposed by other modules.
- **Why:** prevents cycles, keeps the deterministic core free of framework/infra, and keeps `ai` structurally unable to make authoritative decisions.
- **Rejected:** allowing any module to import any other (cycles, hidden coupling, untestable core).
- **Implications:** where `risk` needs reconciliation data it takes it as input (passed by a service) rather than querying reconciliation's tables; a documented dependency graph (§D) is part of the spec and enforced.

### 5.3 Boundary example (no code — a contract sketch)

```
reconciliation.service.run(org_id, gstin_id, period, ruleset_version)
    → ReconciliationRun{ id, summary_counts, engine_version, ruleset_version }
      persists ReconciliationResult rows (§16)

risk.service.recompute(org_id, gstin_id, period)
    reads: reconciliation results (via reconciliation's read interface),
           eligibility ruleset (versioned), supplier history (suppliers' read interface)
    writes: itc_status_records, itc_exposure_snapshots, action_urgency, risk_factors
    returns: nothing to the caller beyond a completion event; UI reads via risk read models
```

**What/Why/Rejected/Implications** as above — the point of the sketch is that modules exchange **versioned data structures through interfaces**, so each can be tested with fixture inputs and each computed row can name the versions that produced it (P6).

---

# 6. Database architecture overview

PostgreSQL is the single system of record. This section covers the *shape* of the schema and the conventions that every table obeys; the tenancy mechanics are in §7, the hierarchy in §9, and the computed-result tables in §16–§20.

### 6.1 One relational database, chosen deliberately

- **What:** a single PostgreSQL instance holds all tenant and system data.
- **Why:** the data is deeply relational (firm → org → GSTIN → invoices → line items → reconciliation results → status/exposure), needs multi-row transactional integrity (a reconciliation run writes many rows atomically), and benefits from constraints, RLS, and strong typing — all Postgres strengths. It also gives us JSONB for the few semi-structured places (raw imported rows, reasons payloads) without leaving the relational model.
- **Rejected:** (a) a document store (Mongo) — we would lose foreign keys, constraints, transactions, and RLS, the very things a compliance ledger needs; (b) a separate analytics store on day one — no need yet (§39 covers when); (c) SQLite — insufficient for concurrent workers and RLS.
- **Implications:** we lean on Postgres features (constraints, RLS, partial indexes, JSONB, generated columns) rather than re-implementing them in app code.

### 6.2 Universal table conventions

Every table follows these rules so the schema is predictable for Codex and safe by default:

```
id              UUID primary key (app-generated, v7/time-ordered where helpful for index locality)
org_id          UUID  → tenancy key on EVERY tenant-owned table (§7); NOT NULL; FK to organizations
created_at      timestamptz NOT NULL default now()
updated_at      timestamptz NOT NULL
created_by      UUID user ref where a human/system actor is meaningful
soft_delete     deleted_at timestamptz NULL  (soft delete for tenant data; hard delete only via retention job §37/§31)
money fields    BIGINT, named *_paise, integer minor units only (P5); NEVER numeric/float for money
enums           Postgres enum or text + CHECK constraint mirroring the canonical vocabulary (§4.4)
provenance      data_source enum {USER_UPLOAD, DERIVED, SYSTEM, (future) GSTN_LIVE} where the row's origin matters (P8)
versioning      engine_version / ruleset_version on computed tables (P6)
```

- **What:** a fixed column contract plus money-as-BIGINT-paise and enum-as-CHECK across the board.
- **Why:** uniformity makes the schema learnable and lets tenancy/audit/versioning be applied mechanically rather than per-table guesswork; CHECK-backed enums stop vocabulary drift at the storage layer.
- **Rejected:** per-table ad hoc conventions (cognitive load, inconsistency); storing money as numeric "because it's close enough" (invites float coercion, breaks exact-match reconciliation).
- **Implications:** a base repository and migration templates encode these defaults; a schema test asserts no money column is a floating type and every tenant table has `org_id` + an RLS policy.

### 6.3 Entities (the V1 set, grouped)

From PRODUCT_SPEC §14, organized by lifecycle. Details of computed tables are in later sections.

```
Identity & tenancy:   firms, organizations, users, memberships, gst_registrations
Master data:          suppliers
Books (buyer side):   invoices, invoice_line_items
GSTN artefacts:       gst_filing_records (GSTR-2B / 2A rows; GSTR-1/IFF signals), ims_actions
Reconciliation:       reconciliation_runs, reconciliation_results
Risk (4 layers):      itc_status_records, itc_exposure_snapshots, action_urgency,
                      supplier_reliability, risk_factors
Workflow:             actions, action_events (resolution history), notifications
Platform:             uploaded_documents, audit_logs, import_batches, job_runs
```

- **What:** the canonical entity list, with `ims_actions`, `action_events`, `import_batches`, and `job_runs` made explicit as first-class tables.
- **Why:** IMS is a first-class workflow (constraint from the spec), resolution needs an event history (§22), imports need a batch header for partial-failure handling (§11), and jobs need a durable record for observability (§24) — so each earns a table rather than being smuggled into a JSON blob.
- **Rejected:** collapsing IMS decisions or resolution steps into columns on `invoices`/`actions` (loses history and auditability, which are the point).
- **Implications:** slightly more tables, but each computed/workflow fact is queryable, auditable, and time-stamped.

### 6.4 Migrations & schema evolution

- **What:** versioned, forward-only migrations (Alembic) checked into the repo; every schema change is a migration, applied in CI and on deploy; no manual DDL in any environment.
- **Why:** reproducibility (P6) extends to schema; a solo dev must be able to rebuild the DB deterministically and roll forward safely.
- **Rejected:** ORM auto-create/`create_all` (drift, no history, unsafe in prod); hand-run SQL (unrepeatable).
- **Implications:** migrations are reviewed like code; destructive migrations require an explicit, separate step and a backup checkpoint (§37).

### 6.5 Indexing posture

- **What:** index the tenant + hot-query paths deliberately: `(org_id, gstin_id, period)` composite on invoices/filing/results; supplier lookups on `(org_id, supplier_gstin)`; status/exposure on `(org_id, period, status)`; partial indexes for "open actions" and "unreflected ITC". Add indexes from observed query plans, not speculatively.
- **Why:** the dominant access pattern is "one org, one GSTIN, one period, filtered by status/urgency"; these composites keep the Cockpit/Risk Center fast at MVP volumes.
- **Rejected:** indexing everything (write amplification, wasted space) or nothing (slow lists); both are avoidable with the known access patterns.
- **Implications:** `org_id` leads most composite indexes (which also complements RLS); index changes ship as migrations with the query they serve noted.

---

# 7. Multi-tenant architecture

Constraint 7 (tenant isolation from day one) and P4 (defence in depth). This is the most safety-critical section in the document.

### 7.1 Tenancy model — shared schema, row-scoped by `org_id`

- **What:** a **single shared schema**; every tenant-owned row carries `org_id`; the **Organization** is the tenancy boundary (the client business / GSTIN-owner). A CA **Firm** groups organizations (§9) but the hard isolation key is `org_id`.
- **Why:** a CA practice manages tens–hundreds of client orgs; shared-schema-with-`org_id` is the only model a solo dev can operate at that fan-out while still isolating rigorously. It also makes cross-client *practice* views (the Cockpit) a simple authorized multi-org query rather than a cross-database join.
- **Rejected:** (a) **schema-per-tenant** — hundreds of schemas to migrate and back up, painful for a solo dev, and cross-client practice views become ugly; (b) **database-per-tenant** — even worse operationally, and pointless at our scale; (c) **no tenant key, rely on app joins** — one missed join = breach.
- **Implications:** `org_id` is non-negotiable on every tenant table; the Firm→Org grouping is an authorization concern layered *above* the isolation key, never a replacement for it.

### 7.2 Defence in depth — app scoping AND database RLS

- **What:** two independent enforcement layers:
  1. **Application:** a mandatory tenant-context (set per request from the authenticated principal's authorized org scope) that every repository automatically applies; no repository method issues a tenant query without an `org_id` filter.
  2. **Database:** PostgreSQL **Row-Level Security** policies on every tenant table keyed off a session variable (e.g. `app.current_org_ids`) set at the start of each DB transaction. Even a hand-written or buggy query cannot read another tenant's rows.
- **Why:** app scoping is fast and expressive but fallible (a forgotten filter); RLS is the backstop that turns a code bug into "zero rows" instead of "someone else's data." Together they make a leak require *two* simultaneous failures.
- **Rejected:** app-only (single point of failure — the exact class of bug most likely in a fast-moving solo codebase); RLS-only (awkward for multi-org practice views and less expressive for complex authz).
- **Implications:** connection/session management must reliably set and reset the org-scope GUC per transaction (including on pooled connections and in workers); a background job must set the tenant context for the org it is processing before touching data. This plumbing is written once in `platform` and used everywhere.

```
Request │ authenticate → resolve principal's authorized org scope
        ▼
  tenant-context middleware  ── sets ──▶  request-scoped OrgScope {allowed_org_ids, active_org_id}
        ▼
  service/repository  ── every query filtered by active_org_id ∈ allowed ──▶  DB txn
        ▼
  BEGIN; SET LOCAL app.current_org_ids = '...';   ← RLS reads this
  ...queries... (RLS policy: org_id = ANY(current_org_ids))
  COMMIT;  (GUC reset with the transaction)
```

### 7.3 The practice (cross-org) view without breaking isolation

- **What:** the Practice Cockpit shows many clients at once. It runs as a query over the **set** of orgs the principal is authorized for (`allowed_org_ids`), never "all orgs." RLS is set with that same set.
- **Why:** the Cockpit is a legitimate multi-tenant read *within one firm's authorized scope* — isolation is "you see the orgs you're entitled to," not "one org at a time."
- **Rejected:** a privileged path that bypasses RLS for the Cockpit (defeats the backstop); per-org N calls fanned from the client (slow, leaks ranking logic to the client).
- **Implications:** authorization computes `allowed_org_ids` from firm membership + role (§8/§9); the same set drives both app scoping and the RLS GUC, so the Cockpit can never show an org outside the firm's entitlement.

### 7.4 Tenant-isolation testing is release-blocking

- **What:** a dedicated isolation test suite: for every tenant table, assert that principal A cannot read/write principal B's rows via any endpoint, and that RLS denies cross-org reads even with a deliberately "buggy" unscoped query. This suite must pass to release (§34).
- **Why:** isolation is the one property whose failure is existential; it deserves its own guardrail, not just incidental coverage.
- **Rejected:** trusting code review alone (humans miss the one forgotten filter).
- **Implications:** test fixtures always create ≥2 orgs across ≥2 firms; "seeds one org" is not an acceptable fixture for tenant tables.

---

# 8. Authentication and authorization

### 8.1 Authentication — server sessions over httpOnly cookies

- **What:** email/password authentication with a strong hash (Argon2id/bcrypt), **server-side sessions** referenced by a signed, `httpOnly`, `Secure`, `SameSite` cookie; **TOTP-based MFA** available (and encouraged for firm admins) given the sensitivity of the data. Session records are revocable server-side.
- **Why:** for a first-party SPA on one origin, cookie sessions are simpler and safer than hand-rolled JWT storage (no token-in-JS XSS exfiltration, trivial server-side revocation, no silent-refresh gymnastics). MFA matches the "handling many clients' financial data" threat model.
- **Rejected:** (a) **JWT in localStorage** — XSS-exfiltratable, hard to revoke, a common fintech footgun; (b) rolling our own OAuth server — unjustified complexity; (c) a third-party IdP dependency in V1 — added integration/cost before PMF (kept as a later option for firms that want SSO — §39/roadmap).
- **Implications:** CSRF defence is required for cookie auth (SameSite + CSRF token on state-changing requests); sessions have idle + absolute timeouts; login is rate-limited (§30). A clean interface leaves room to add SSO/OIDC later without reworking authz.

### 8.2 Authorization — RBAC scoped by the hierarchy

- **What:** role-based access control with a small, explicit role set evaluated **within a scope** (firm or org):
  - `FIRM_OWNER` / `FIRM_ADMIN` — manage the firm, its members, and all client orgs under it.
  - `PREPARER` (staff accountant) — work within assigned client orgs (reconcile, resolve actions).
  - `REVIEWER` — review/approve within assigned orgs (read + sign-off, limited mutations).
  - `CLIENT_VIEWER` — a client-business user with read (and limited action) access to *their own* org only.
  - `SYSTEM` — internal principal for jobs (scoped per-org at run time).
  Permissions are checked as (action, resource, scope) with the principal's memberships resolving the allowed scope.
- **Why:** mirrors how a CA practice actually delegates (owner → staff → reviewer) and supports the eventual client-facing viewer without redesign; scope-aware checks are what make `allowed_org_ids` (§7.3) correct.
- **Rejected:** (a) a single "admin/user" flag — too coarse for a practice with staff and clients; (b) full ABAC/policy-engine — over-engineered for V1's role count; adopt only if roles proliferate.
- **Implications:** `memberships` links users to firm/org with a role; an authz guard resolves permissions centrally; every endpoint declares its required (action, scope). Authorization decisions are audit-logged (§27) for sensitive actions.

### 8.3 Relationship between authn, authz, and tenancy

```
login (password + optional TOTP) ──▶ session cookie
        │
        ▼
principal ──▶ memberships ──▶ roles per (firm/org) ──▶ allowed_org_ids + permissions
        │                                                    │
        └───────────────► tenant-context (§7) ◄──────────────┘
                          (drives app scoping + RLS GUC)
```

- **What:** authn establishes *who*, authz + memberships establish *what and where*, and both feed the tenant context that enforces isolation.
- **Why:** keeping these three concerns distinct but connected is what lets the Cockpit be powerful (multi-org) yet safe (only entitled orgs).
- **Rejected:** conflating role with tenancy (e.g., "admin sees everything") — breaks isolation across firms.
- **Implications:** there is **no global super-admin over tenant data** in the product surface; internal support access, if ever needed, is a separate, audited, break-glass path — not a role in the app.

---

# 9. Organization / CA firm / client / GSTIN hierarchy

This is the backbone the whole product hangs on; the UX's two altitudes map directly onto it.

### 9.1 The hierarchy

```
Firm (optional)                         e.g. a CA practice  ── Practice altitude
  └── Organization (the client business, tenancy boundary = org_id)
        └── GST Registration (GSTIN; a business may hold several, one per state)
              └── period-scoped data: invoices, 2B rows, IMS actions,
                  reconciliation results, ITC status/exposure, actions
  (a direct MSME customer = a Firm with a single Organization, or an Organization with no Firm)
```

- **What:** four levels — **Firm** (optional grouping), **Organization** (the tenant/business), **GST Registration** (GSTIN, the compliance unit), and **period-scoped data** beneath each GSTIN.
- **Why:** it matches legal/GST reality (a business is one entity but files per-GSTIN per-state, per tax period) *and* the two buyer shapes: a CA firm managing many client orgs, and a standalone MSME (a firm-of-one or org with no firm). Putting GSTIN as its own level is essential because ITC, 2B, and filings are all **per-GSTIN per-period**, not per-business.
- **Rejected:** (a) flattening business and GSTIN into one entity — breaks for multi-state businesses and misrepresents how filing works; (b) making Firm mandatory — excludes direct MSME users; (c) hanging data off Organization instead of GSTIN — would corrupt period/ITC math for multi-GSTIN orgs.
- **Implications:** `organizations` is the `org_id` tenancy key; `gst_registrations` belongs to an org; nearly all operational tables carry both `org_id` and `gstin_id` + `period`. The context bar's (Client, Period) selectors resolve to (org + gstin, period).

### 9.2 Periods as first-class

- **What:** the GST tax period (month `YYYY-MM`, or quarter for QRMP filers) is an explicit dimension on operational data, with a canonical representation and a filer-frequency flag on the GSTIN (monthly vs QRMP).
- **Why:** every number in the product is "as of a period"; 2B, IMS, reconciliation, ITC status and exposure are all period-bound. QRMP (quarterly) filers behave differently and must be modelled, not assumed monthly. *(QRMP mechanics/threshold = [CONFIRM-CA] per project memory.)*
- **Rejected:** deriving period from dates on the fly (ambiguous around period boundaries, credit notes, amendments) or assuming everyone files monthly (wrong for many MSMEs).
- **Implications:** a small period utility (canonicalize, compare, iterate) in `platform`; the GSTIN carries filing frequency; reports and snapshots are keyed by period.

### 9.3 Membership & scope resolution

- **What:** `memberships(user, firm|org, role)` produces, per principal, the set of orgs they may act in and at what role — the `allowed_org_ids` used by tenancy and the Cockpit.
- **Why:** the same structure serves firm staff (many orgs via firm membership) and a client viewer (one org), and makes onboarding a new client a matter of adding an org under the firm.
- **Rejected:** per-user per-org ACL rows without the firm grouping (explodes in a practice with hundreds of clients; no natural "whole firm" grant).
- **Implications:** granting "firm access" implicitly authorizes its orgs (subject to role), while client viewers get an explicit single-org membership; onboarding (§ import) creates org + gstin + membership atomically.

---

# 10. Invoice ingestion pipeline

"Invoice ingestion" here means getting the **buyer's books (purchase register)** and the **GSTN artefacts (GSTR-2B, later IMS/2A)** into normalized, reconciliation-ready rows. In V1 this is **file-based** (`[SIMULATED-MVP]`/user-supplied); live GSTN is deferred to a later phase.

### 10.1 Pipeline stages

```
 upload ─▶ stage(raw) ─▶ detect+map ─▶ validate ─▶ normalize ─▶ persist(domain rows) ─▶ ready-for-recon
   │           │             │            │            │              │                      │
uploaded_   import_      column-map   row errors   normalization/   invoices /            reconciliation
documents   batches      (per source) collected    (§14)            gst_filing_records    can run
(§25)       (header)     saved as      per row                       ims_actions
                         a mapping                                    (typed, paise)
```

- **What:** a staged pipeline — durable raw capture first, then mapping, validation, normalization, and only then typed domain rows — with an `import_batches` header tracking counts and status, and per-row errors collected rather than aborting the whole file.
- **Why:** imports are the messiest, most failure-prone part of the product (users bring Tally/Busy exports, hand-made Excel, portal JSON). Capturing raw first means we can re-map and re-run without asking for the file again; per-row error collection means one bad row doesn't sink a 1,200-row upload — matching the UX's forgiving import flow.
- **Rejected:** parse-straight-into-domain-tables (a single bad row aborts everything; no re-map; no provenance); trusting the file blindly (garbage propagates into ITC math).
- **Implications:** every imported domain row links back to its `import_batch` and raw source (provenance, P8); re-import is idempotent per batch (§11.3); heavy parsing runs as a background job (§24) with progress.

### 10.2 Source types in V1

- **What:** three ingestion sources: **Purchase Register** (buyer books — Excel/CSV; §11), **GSTR-2B** (GSTN ITC statement — official JSON/Excel; §12), and **IMS actions** (accept/reject/pending/no-action — file or in-app; §13). Each has its own parser + mapping profile.
- **Why:** these three are exactly what the deterministic reconciliation needs (books vs 2B, adjusted by IMS). Sales/GSTR-1 and live 2A are out of V1 scope.
- **Rejected:** a single generic importer for all sources (the schemas and validation differ enough that one importer becomes a mess of conditionals); PDF/scan ingestion in V1 (OCR risk/complexity before PMF).
- **Implications:** a small parser-per-source design behind a common `Importer` interface; adding a source later (e.g. live 2B) is a new implementation, not a rewrite.

### 10.3 Provenance & trust

- **What:** every ingested row records `data_source`, `import_batch_id`, original row number, and (for GSTN artefacts) the file's stated generation date/period. Nothing is presented as authoritative beyond what its source warrants.
- **Why:** constraint P8 and the product's verify-don't-assert stance — the UI must be able to say "from your upload dated X," not imply live-GSTN certainty.
- **Rejected:** discarding source metadata after parse (can't explain or re-audit later).
- **Implications:** provenance columns are part of the domain tables, surfaced in Invoice detail (UX) and available to audit (§27).

---

# 11. Purchase register import

### 11.1 The core problem: arbitrary columns

- **What:** a mapping-driven importer. The user uploads Excel/CSV; the system detects headers, proposes a **column mapping** to the canonical purchase-invoice fields, lets the user confirm/adjust, and **saves the mapping profile per org** for reuse.
- **Why:** purchase registers come from Tally, Busy, Zoho, Marg, or hand-built sheets — column names/order are never standard. A saved per-org mapping means a firm maps a client's format once and every future upload is one click. This is the difference between a usable import and an abandoned one.
- **Rejected:** demanding a fixed template (users won't/can't reformat their accounting exports; guarantees drop-off); pure auto-detection with no confirmation (silent mismapping corrupts ITC math — unacceptable).
- **Implications:** a `column_mapping` structure stored per (org, source-signature); a mapping/confirmation step in the API + UI; canonical field targets defined once (invoice no, date, supplier GSTIN, supplier name, taxable value, IGST/CGST/SGST/cess, place of supply, invoice type, ITC eligibility flag if present).

### 11.2 Canonical purchase-invoice fields (target of mapping)

```
supplier_gstin        (validated format; may be blank for unregistered — flagged)
supplier_name
invoice_number        (raw + normalized §14)
invoice_date          (period-classified §9.2)
taxable_value_paise   BIGINT
igst_paise / cgst_paise / sgst_paise / cess_paise   BIGINT each
invoice_type          {REGULAR, DEBIT_NOTE, CREDIT_NOTE, IMPORT, ...}
place_of_supply
books_itc_eligibility (buyer's own claim intent, if provided; else UNKNOWN → insufficient data)
line items (optional) → invoice_line_items
```

- **What:** the normalized target schema every mapping resolves to, money in paise.
- **Why:** reconciliation compares like-for-like against 2B; a fixed canonical target is what makes matching deterministic regardless of the messy source.
- **Rejected:** keeping source columns as-is through to reconciliation (matching logic would need to know every vendor's format — brittle).
- **Implications:** amounts are parsed to paise at import (string → integer paise, explicit rounding rule documented once, §14); unparseable money = a row error, never a silent zero.

### 11.3 Validation, errors, and idempotency

- **What:** two-tier validation — **structural** (required fields present, money parses, GSTIN format) collected as per-row errors surfaced for correction; and **batch idempotency** via a per-row natural key (org + gstin + supplier_gstin + normalized invoice no + period + amounts hash) so re-importing the same file doesn't duplicate invoices.
- **Why:** users re-upload "just in case"; without idempotency they'd double-count ITC. Per-row errors let them fix 3 bad rows out of 1,200 rather than redo everything.
- **Rejected:** all-or-nothing imports (poor UX, encourages workarounds); dedup on invoice number alone (collides across suppliers/periods).
- **Implications:** an `import_batches` header holds totals (`rows_total/ok/error/duplicate`); a re-import updates rather than duplicates; a documented dedup key; the "duplicate invoice within books" case is itself a reconciliation reason code (`DUPLICATE`, §16).

---

# 12. GSTR-2B import

### 12.1 2B is a statement, not a guess

- **What:** a dedicated importer for the official **GSTR-2B** (the static, monthly auto-drafted ITC statement) accepting the portal's JSON (preferred, structured) and Excel formats, parsed into `gst_filing_records` typed as `source = GSTR_2B` with the 2B's own period and generation date.
- **Why:** 2B is the authoritative counter-document for ITC matching; its structure is known and stable, so we parse it precisely (supplier GSTIN, invoice details, tax split, 2B ITC-eligibility flags, period). It anchors the deterministic reconciliation.
- **Rejected:** treating 2B like a generic spreadsheet import (loses the reliable structure and eligibility flags the portal provides); using dynamic 2A instead of 2B for the ITC baseline (2A shifts; 2B is the fixed statement ITC is claimed against). *(2B/2A/IMS interplay and any 2026 mechanics = [CONFIRM-CA] per project memory.)*
- **Implications:** a JSON schema for 2B is captured; 2B rows carry their eligibility markers and period; the importer records the 2B generation date so the UI can show "2B as of …" (data-as-of honesty, P8).

### 12.2 2B fields captured

```
supplier_gstin, supplier_name
invoice_number (raw + normalized), invoice_date, period
taxable_value_paise, igst/cgst/sgst/cess_paise
document_type {INVOICE, DEBIT_NOTE, CREDIT_NOTE, ...}
itc_availability flags as provided by 2B
reverse_charge flag
source_generation_date  (the 2B's own "generated on")
```

- **What:** the parsed 2B row shape, money in paise, flags preserved verbatim.
- **Why:** reconciliation and ITC-status logic consume these directly; preserving the portal's flags means we never *infer* eligibility we were told.
- **Rejected:** normalizing away 2B's eligibility/RCM flags (we'd lose authoritative signal and risk fabricating eligibility — constraint 1).
- **Implications:** eligibility flags from 2B are inputs to ITC status (§17), not overridden by any model.

### 12.3 Relationship to reconciliation

- **What:** 2B rows are one side of the match; purchase-register rows are the other. The importer's job ends at clean, typed, period-scoped 2B rows — it makes **no** matching or eligibility *decisions*.
- **Why:** keeps ingestion dumb and deterministic; all comparison lives in the reconciliation engine (§15) where it's testable and explainable.
- **Rejected:** letting the 2B importer pre-match against books (spreads matching logic across modules; breaks the single-engine invariant).
- **Implications:** ingestion → normalized rows; reconciliation → matches. Clean seam (§5).

---

# 13. IMS-related data model and workflow

IMS (Invoice Management System) is a first-class workflow per the product spec: the buyer acts on each inbound invoice (accept/reject/pending), and those actions shape what lands in 2B and the final ITC. *(IMS mandatory-status/mechanics in 2026 = [CONFIRM-CA] per project memory; the architecture models the workflow without asserting the current legal specifics.)*

### 13.1 IMS action model

- **What:** an `ims_actions` table capturing, per counter-document (per org+gstin+period), the buyer's decision using the canonical enum **`ACCEPTED` / `REJECTED` / `PENDING` / `NO_ACTION`** (where `NO_ACTION` = deemed accepted), plus who set it, when, and the source (in-app vs imported).
- **Why:** IMS decisions materially affect ITC, so they must be first-class, historized, and explainable — not a transient flag. Modelling `NO_ACTION` explicitly captures the "deemed accepted" reality rather than pretending silence is nothing.
- **Rejected:** a single column on the invoice/2B row (loses history: an invoice can move PENDING→ACCEPTED); omitting `NO_ACTION` (misrepresents deemed acceptance).
- **Implications:** IMS status is an input to reconciliation and ITC status; changes are audit-logged (§27); the enum is shared vocabulary (§4.4).

### 13.2 Workflow position

```
supplier files (GSTR-1/IFF)
        ▼
inbound docs appear for buyer  ──▶  IMS action {ACCEPT/REJECT/PENDING/NO_ACTION}
        ▼                                        │
GSTR-2B drafted (~generated monthly) ◀───────────┘ (accepted/deemed flow into 2B)
        ▼
reconciliation (books vs 2B, IMS-aware)
        ▼
ITC status + exposure + action urgency
        ▼
GSTR-3B (buyer claims ITC)   ── until filed, IMS/2B can be recomputed [CONFIRM-CA]
```

- **What:** IMS sits between supplier filing and 2B; KarSetu records the buyer's IMS decisions and feeds them into reconciliation and ITC status.
- **Why:** this is the real credit lifecycle; representing it lets KarSetu explain *why* a credit is or isn't available and what action changes it — the product's core promise.
- **Rejected:** ignoring IMS and reconciling books-vs-2B only (misses a decisive lever and mis-explains availability).
- **Implications:** reconciliation and ITC status are "IMS-aware" (they read `ims_actions`); the model records that 2B/IMS remain recomputable until 3B is filed (a period-lock concept, §17.3).

### 13.3 V1 pragmatics

- **What:** in V1, IMS actions may be **imported or set in-app** for analysis/advice; KarSetu does **not** push actions to the GSTN portal (no live integration).
- **Why:** honesty about capability (P8) — we can advise on IMS decisions without claiming to execute them on the portal until live integration exists.
- **Rejected:** implying live IMS submission (would be false in V1).
- **Implications:** the UI frames IMS as "record/plan your IMS decision"; a future phase adds portal push behind the same model.

---

# 14. Data normalization

Normalization is the pure, deterministic pre-step that makes matching reliable. It has **no I/O** and lives in the `normalization` domain package.

### 14.1 What gets normalized

- **What:** deterministic canonicalization of the fields matching depends on:
  - **GSTIN:** trim, uppercase, validate the 15-char structure/checksum; invalid → flagged, not dropped.
  - **Invoice number:** produce a `normalized_invoice_no` (case-fold, strip spaces/separators, optional leading-zero handling) **while preserving the raw** value.
  - **Money:** parse to integer **paise** with one documented rounding rule; reject unparseable (row error).
  - **Dates/period:** parse to ISO date + classify to GST period (§9.2).
  - **Names:** light canonicalization (trim/case/whitespace) for display and as a *weak* signal only — never a match key on its own.
  - **Tax split:** ensure IGST vs CGST+SGST consistency captured (not "corrected").
- **Why:** the same invoice appears in books and 2B with cosmetic differences (spacing, case, leading zeros); normalizing these deterministically is what lets exact/tolerance matching work without fuzzy guessing. Preserving raw values keeps every transformation explainable (P1).
- **Rejected:** normalizing inside the matcher (mixes concerns, hard to test); destructive normalization that discards raw (breaks explainability); "smart" name-based normalization as a match key (unreliable, non-deterministic feel).
- **Implications:** normalization outputs a typed, canonical record carrying **both** raw and normalized forms; it is exhaustively unit-tested with adversarial inputs (odd spacing, unicode, leading zeros, negative/credit amounts).

### 14.2 Normalization is explainable and versioned

- **What:** normalization rules are versioned (part of `ruleset_version`), and any transformation that could affect a match (e.g. leading-zero stripping) is recorded so a result can show "matched after normalizing invoice no 'INV-007' ↔ '7'".
- **Why:** a match must be explainable down to why two superficially different strings were treated as equal (P1/P6).
- **Rejected:** silent normalization (a user can't understand or trust a match they can't see the basis for).
- **Implications:** the reconciliation reason payload (§16) can reference the normalization step that enabled a match; changing a normalization rule bumps the ruleset version.

### 14.3 What normalization must NOT do

- **What:** it must not infer missing tax amounts, guess a GSTIN, fabricate eligibility, or "fix" data using an LLM. Unknown stays unknown (→ insufficient data downstream).
- **Why:** constraints 1, 4, 5 — normalization is mechanical canonicalization, not interpretation.
- **Rejected:** LLM-assisted "cleanup" of financial fields (introduces non-determinism and fabrication risk into the money path — forbidden).
- **Implications:** anything genuinely ambiguous becomes a flagged row / insufficient-data state, handed to reconciliation and, ultimately, a human.

---

# 15. Deterministic reconciliation engine

This is the heart of KarSetu and the strictest part of the architecture. **Constraint 2: reconciliation is deterministic and explainable.** No ML, no LLM, no randomness — ever — in this engine.

### 15.1 Definition and guarantees

- **What:** a **pure function** `reconcile(books_rows, twob_rows, ims_actions, ruleset) → results` living in the `reconciliation` domain package. Given identical inputs and ruleset version, it always produces identical outputs. It emits, for every books row and every 2B row, a **match outcome + a machine-readable reason** referencing the exact rule and fields that decided it.
- **Why:** the buyer signs their name to these numbers. Determinism makes the output testable and reproducible (P1/P6); explainability makes it defensible to a client or a tax officer. These aren't features — they're the product's licence to exist.
- **Rejected:** ML/similarity-model matching (non-deterministic feel, unexplainable, unauditable); LLM adjudication (fabrication + non-reproducibility — forbidden by constraint 1); a black-box score per invoice (violates "explainable reasons").
- **Implications:** the engine takes no clock, no DB, no network; all "config" (tolerances, toggles) arrives as a **versioned ruleset** argument; every result stores `engine_version` + `ruleset_version`.

### 15.2 The matching ladder (ordered, deterministic stages)

The engine applies stages in a fixed order; the first stage that resolves a pair wins, and the outcome records which stage/rule fired.

```
Stage 0  Normalize (§14)                → canonical keys (raw preserved)
Stage 1  Exact match                    → same supplier GSTIN + normalized inv no + period
                                          + exact tax split (paise-equal)     → MATCHED
Stage 2  Duplicate detection            → 2+ books rows or 2+ 2B rows collapse → DUPLICATE reason
Stage 3  Tolerance match                → keys equal, amounts within a defined
                                          paise/percent tolerance             → MATCHED_WITH_DIFF (+VALUE/TAX_MISMATCH)
Stage 4  Deterministic near-match       → strong-key equal (GSTIN+period+amount)
                                          but invoice-no variance within a
                                          bounded, rule-based edit distance    → MATCHED_WITH_DIFF (+INVOICE_NO_VARIANCE)
Stage 5  Structured discrepancy classify→ keys align but a specific field diverges
                                          → one of the mismatch reason codes
Stage 6  Unmatched classification       → in books only → MISSING_IN_2B
                                          in 2B only    → MISSING_IN_BOOKS
Stage 7  Confidence + review flag       → assign deterministic confidence tier;
                                          ambiguous/low → route to human review (never auto-decide)
```

- **What:** a fixed ladder from exact → tolerance → bounded rule-based near-match → classified discrepancy → unmatched, then a confidence/review gate. "Fuzzy" here means **bounded, rule-based, deterministic** variance handling (e.g. an explicit invoice-number edit-distance threshold), not statistical similarity.
- **Why:** ordering makes the outcome unambiguous and explainable ("matched at Stage 1: exact"; "Stage 4: invoice no 'INV/07' vs 'INV-7', within edit distance 2, amounts paise-equal"). It captures the real-world messiness (spacing, one-character invoice typos, small rounding) without ever guessing.
- **Rejected:** a scoring free-for-all that combines signals into one number (can't explain *why*); unbounded fuzzy matching (starts inventing matches); resolving low-confidence cases automatically (violates human-in-the-loop for money).
- **Implications:** each stage is independently unit-tested with fixtures; tolerances and edit-distance bounds are **ruleset parameters** (versioned), not magic numbers in code; "confidence" is a deterministic tier derived from which stage matched + how far inside tolerance, **not** a probability from a model.

### 15.3 Mismatch reason codes (canonical)

- **What:** the engine classifies every non-exact outcome using the shared vocabulary: `VALUE_MISMATCH`, `TAX_MISMATCH`, `GSTIN_MISMATCH`, `INVOICE_NO_VARIANCE`, `PERIOD_DATE_DIFF`, `MISSING_IN_2B`, `MISSING_IN_BOOKS`, `DUPLICATE`, `CREDIT_NOTE_ISSUE`.
- **Why:** a fixed reason taxonomy is what turns "these don't match" into an *actionable* explanation and lets the risk/action layers respond by category. Shared codes keep engine, API, and UI in lockstep.
- **Rejected:** free-text mismatch descriptions (unclassifiable downstream, inconsistent); a generic "mismatch" flag (not actionable).
- **Implications:** reason codes are an enum (DB CHECK + API + UI); each result may carry one or more codes with the specific field deltas (in paise) attached.

### 15.4 Human review is part of the engine's contract

- **What:** low-confidence/ambiguous pairs are **flagged for review**, not auto-resolved; a human decision is recorded and can override an engine suggestion, with the override audited and attributed.
- **Why:** constraint spirit — the machine proposes, the professional disposes, for anything uncertain. This is also how the engine stays trustworthy: it never pretends to certainty it lacks.
- **Rejected:** auto-accepting best-guess matches (silent errors in ITC); blocking everything for review (defeats the automation value).
- **Implications:** the result model (§16) has states for "needs review" and "human-confirmed/overridden"; overrides are first-class, versioned, and audit-logged (§27).

---

# 16. Reconciliation result model

### 16.1 Run + result structure

- **What:** two tables. `reconciliation_runs` (one per execution: org, gstin, period, `engine_version`, `ruleset_version`, timing, summary counts, status). `reconciliation_results` (one row per matched pair or unmatched document) holding: references to the books row and/or 2B row, the **outcome** (`MATCHED`, `MATCHED_WITH_DIFF`, `DUPLICATE`, `UNMATCHED_BOOKS`, `UNMATCHED_2B`, `NEEDS_REVIEW`), the **match stage** that fired, **reason codes**, per-field **deltas in paise**, a deterministic **confidence tier**, and human-review/override fields.
- **Why:** separating the run from its results gives us reproducible, comparable snapshots over time (re-run in July vs August are distinct runs, both explainable) and a clean summary for the UI headline; per-pair reasons/deltas are what power Invoice detail and the "Why" popover.
- **Rejected:** mutating results in place on re-run (destroys history and reproducibility — P6); storing only summary counts (can't explain individual invoices).
- **Implications:** re-running creates a **new** run + new result rows; the latest run per (org, gstin, period) is the "current" view; prior runs remain for audit/diff.

```
reconciliation_runs
  id, org_id, gstin_id, period, engine_version, ruleset_version,
  started_at, finished_at, status, counts{matched, with_diff, duplicate,
  unmatched_books, unmatched_2b, needs_review}
      │ 1..N
reconciliation_results
  id, org_id, run_id, books_invoice_id?, twob_record_id?,
  outcome, match_stage, reason_codes[], deltas{taxable_paise, igst_paise, ...},
  confidence_tier, needs_review, human_decision?, decided_by?, decided_at?,
  engine_version, ruleset_version
```

### 16.2 Immutability & re-run semantics

- **What:** result rows are **append-only** per run; corrections come from a new run or a recorded human decision, never an in-place edit of a computed field.
- **Why:** reproducibility and audit (P6/§27) — the number shown on any past date must be re-derivable.
- **Rejected:** editing computed rows (untraceable drift).
- **Implications:** downstream layers (status/exposure) always read from a specific `run_id`, so the four layers are internally consistent (they describe the same run).

### 16.3 Explainability payload

- **What:** each result carries a structured, human-readable reason (e.g. `{stage: TOLERANCE, codes:[TAX_MISMATCH], deltas:{igst_paise:-1200}, note:"IGST differs by ₹12.00 within tolerance ₹X"}`), consumable by both the UI and (read-only) the `ai` explainer.
- **Why:** "explainable reasons" (constraint 4) must be data, not prose generated on the fly — so it's consistent, testable, and the LLM can *render* it without inventing it.
- **Rejected:** generating explanations from an LLM at read time (fabrication risk, inconsistency); no structured reason (UI/AI would have to guess).
- **Implications:** the reason schema is versioned with the engine; the `ai` module may only *paraphrase* this payload, never compute a new basis (§40).

---

# 17. ITC status model (Layer 1 of 4)

The four intelligence layers are kept **separate and individually explainable** — never fused into one score (product constraint). Layer 1 is the lifecycle status of each credit.

### 17.1 The status enum

- **What:** `itc_status_records` assigns each relevant invoice/credit, per period, exactly one **ITC Lifecycle Status** from the canonical enum: `REFLECTED_MATCHED`, `NOT_YET_REFLECTED`, `REFLECTED_DISCREPANCY`, `UNDER_REVIEW`, `IN_2B_NOT_IN_BOOKS`, `POTENTIALLY_INELIGIBLE`, `RESOLVED_RECOVERED`, `REVERSED`.
- **Why:** status is the precise, no-loss vocabulary that replaces vague "ITC loss" language. It is the deterministic interpretation of reconciliation + IMS + eligibility flags into "where does this credit stand right now."
- **Rejected:** a boolean "matched/unmatched" (too coarse; can't express "not yet reflected" vs "ineligible"); a numeric score (opaque, un-actionable, violates layer-separation).
- **Implications:** status is a deterministic function of (reconciliation result + IMS action + 2B eligibility flags + period-lock), stored per period with `engine_version`/`ruleset_version`, and is the primary sort/filter dimension in the Risk Center.

### 17.2 Derivation is deterministic and reason-bearing

- **What:** a pure `derive_status(result, ims_action, twob_flags, period_state) → (status, reasons[])`; e.g. matched + eligible → `REFLECTED_MATCHED`; in books, absent from 2B, supplier hasn't filed → `NOT_YET_REFLECTED`; matched but tax delta → `REFLECTED_DISCREPANCY`; in 2B only → `IN_2B_NOT_IN_BOOKS`; blocked-category/RCM/eligibility flag → `POTENTIALLY_INELIGIBLE`. Every assignment stores the reasons that produced it.
- **Why:** deterministic + explainable (constraints 2/4) applied to status; `POTENTIALLY_INELIGIBLE` is deliberately *potential* — the system flags, it does not adjudicate eligibility (constraint 1). *(Specific blocked-credit/Sec 17(5) rules = [CONFIRM-CA].)*
- **Rejected:** an LLM classifying eligibility (forbidden authoritative tax decision); hard-coding "ineligible" verdicts (we flag for professional judgement instead).
- **Implications:** eligibility-related statuses are framed as "potentially/verify," never as a final legal determination; the rules that assign them are versioned and CA-reviewable.

### 17.3 Period state and transitions

- **What:** status is period-scoped and transitions as data changes (e.g. `NOT_YET_REFLECTED` → `REFLECTED_MATCHED` once the supplier files and 2B updates), with the period treated as open/recomputable until GSTR-3B is filed, then locked. `RESOLVED_RECOVERED`/`REVERSED` are terminal outcomes tied to resolution (§22). *(3B-lock timing = [CONFIRM-CA].)*
- **Why:** credits genuinely move through a lifecycle; modelling transitions (not just a static label) is what lets KarSetu say "this improved since last period" and drive the right action urgency.
- **Rejected:** recomputing silently with no history (can't show movement); never locking (misrepresents filed periods).
- **Implications:** status history is retained per run/period; a "period locked" flag stops mutation post-3B; transitions are inputs to urgency (§19) and to supplier behaviour (§20).

---

# 18. ITC exposure model (Layer 2 of 4)

### 18.1 Exposure is bucketed money, never one "loss" number

- **What:** `itc_exposure_snapshots` aggregates credit **amounts in paise** into the canonical buckets — **Available / Not-yet-reflected / Under-review / Potentially-ineligible / Time-critical / Recovered** — per org+gstin+period, derived directly from ITC status (§17).
- **Why:** the product forbids collapsing exposure into a single scary "loss" figure. Buckets tell an honest, actionable story: what's safe, what's merely delayed, what needs a decision, what's urgent. This bucket set is exactly what the UX **Exposure Bar** renders.
- **Rejected:** a single "ITC at risk" number (dishonest — conflates deferred with ineligible; the banned loss-language); percentage-only display (hides the rupee reality CAs need).
- **Implications:** exposure is a deterministic roll-up of status → bucket with amounts summed in integer paise; each bucket total is drill-through to its constituent invoices (explainability); snapshots are period-stamped and versioned so trends are real comparisons.

```
itc_exposure_snapshots
  id, org_id, gstin_id, period, as_of, run_id,
  available_paise, not_yet_reflected_paise, under_review_paise,
  potentially_ineligible_paise, time_critical_paise, recovered_paise,
  engine_version, ruleset_version
        │ every bucket total → drill-through to itc_status_records → invoices
```

### 18.2 Time-critical is a derived, deadline-aware view

- **What:** the **Time-critical** bucket flags amounts whose window to act is closing (e.g. approaching a filing/claim deadline), computed deterministically from period + deadline rules.
- **Why:** urgency about money is the product's punch; but it must be rule-based and explainable ("time-critical because period X's claim window closes on date Y"). *(Exact claim-window/ITC time-limit rules = [CONFIRM-CA].)*
- **Rejected:** a model predicting urgency (unexplainable); ignoring deadlines (misses the core value).
- **Implications:** deadline rules are versioned config, CA-reviewable; time-critical overlaps other buckets by design (an amount can be both not-yet-reflected and time-critical) — the model records both the bucket and the deadline reason.

### 18.3 Insufficient data is representable in exposure

- **What:** where inputs are missing (no 2B imported, books incomplete), exposure explicitly reports **coverage/insufficient-data** rather than presenting a confident total.
- **Why:** constraint 5 — a total computed from half the data must not masquerade as complete.
- **Rejected:** defaulting missing inputs to zero (fabricated confidence).
- **Implications:** snapshots carry coverage metadata (e.g. "2B not imported for this period"); the UI shows an honest "incomplete" state instead of a misleading number.

---

# 19. Action urgency model (Layer 3 of 4)

### 19.1 Ordinal urgency, deterministic

- **What:** `action_urgency` assigns each attention-worthy item an ordinal level from the canonical set **Critical / Soon / Monitor / None**, derived deterministically from status, exposure bucket (esp. time-critical), amount magnitude, and deadline proximity — with reasons.
- **Why:** the accountant's first question is "what do I do *first*?" An explainable ordinal ranking answers that in the 30-second doctrine, and being ordinal (not a 0–100 score) keeps it honest and stable.
- **Rejected:** a continuous risk score (false precision, unexplainable ordering); urgency from an LLM (non-deterministic, forbidden for a money-driving decision).
- **Implications:** urgency is a pure function of the other layers + deadline rules; it drives default sort in the Risk Center and Action Center; each level carries its "why" (e.g. "Critical: ₹X time-critical, window closes in 4 days").

### 19.2 Urgency composes the other layers but stays separate

- **What:** urgency **reads** status and exposure but is stored as its own layer, not merged into them.
- **Why:** separation (product constraint) means a user can see *status* (where the credit stands), *exposure* (how much), and *urgency* (how soon) independently and understand each — rather than one blended number that explains nothing.
- **Rejected:** folding urgency into status or exposure (loses the ability to explain each dimension; the anti-goal of "one AI score").
- **Implications:** four tables, four explanations; the Action Center (§21) turns urgency into recommended next steps.

---

# 20. Supplier filing behaviour / reliability model (Layer 4 of 4)

**Constraint 3: begin with transparent rules/statistics; use ML only when sufficient historical data exists.** This layer is where that constraint is operationalized.

### 20.1 V1 is transparent statistics, not ML

- **What:** `supplier_reliability` classifies each supplier into the canonical labels **Reliable / Watch / Risky / Insufficient-data**, computed from **transparent, explainable statistics** over observed history: on-time-filing rate, frequency of appearing in 2B late, mismatch rate, count of periods observed — each label backed by the numbers that produced it, plus **confidence** and **coverage**.
- **Why:** with little history, a model would overfit or fabricate confidence; transparent stats ("filed late in 4 of the last 6 periods you have data for") are explainable, defensible, and useful on day one. `Insufficient-data` is a real label, not a fallback — you cannot judge a supplier you've seen twice.
- **Rejected:** an ML reliability score in V1 (no data to train on, unexplainable, violates constraint 3); defaulting unknown suppliers to "reliable" or "risky" (both are dishonest — constraint 5).
- **Implications:** the reliability calculator is deterministic over the supplier's observed periods; it stores the component metrics + coverage; a supplier below a minimum observation threshold is `Insufficient-data`, full stop.

### 20.2 The ML boundary — earned, not assumed

- **What:** ML may *augment* (not replace) this layer **only when** there is sufficient per-supplier history, and even then it stays **advisory** and explainable (feature contributions surfaced), never authoritative over ITC or reconciliation. The statistical model remains the floor and the fallback.
- **Why:** constraint 3 and P2 — intelligence is earned by data and always stays at the advisory edge, outside the deterministic money core.
- **Rejected:** jumping to ML for prestige (no data, no explainability, wrong per the constraint); letting reliability feed back into *matching* (would contaminate the deterministic engine — forbidden).
- **Implications:** reliability influences **urgency/prioritization and advice** (e.g. Payment Timing Advisory), never the reconciliation outcome or the ITC math; the model version is recorded; a switch can fall back to pure stats at any time.

### 20.3 Feeding the Payment Timing Advisory (recommendation only)

- **What:** reliability + status + exposure feed the **Payment Timing Advisory** — a *recommendation* (with rationale + disclaimer) about timing supplier payments relative to their filing behaviour. KarSetu **never** holds or moves money.
- **Why:** this is a headline value (help the buyer protect credit by timing payments to reliability) while staying firmly advisory — matching the product's "advisory, not auto-hold" decision.
- **Rejected:** auto-holding payments or integrating payments (out of scope, over-reach, and a trust/liability hazard).
- **Implications:** the advisory is generated deterministically from the layers, always shows its reasons and a disclaimer, and is recorded as advice (not an executed action); it lives in `actions` as a recommendation type (§21).

---

# 21. Action Center architecture

The Action Center is where intelligence becomes work: the product spine's *Recommended Action → Resolution* stages.

### 21.1 Actions are generated, then owned by humans

- **What:** an `actions` table holds discrete, typed recommended actions (e.g. `FOLLOW_UP_SUPPLIER_UNFILED`, `RESOLVE_MISMATCH`, `REVIEW_ELIGIBILITY`, `RECORD_IMS_DECISION`, `PAYMENT_TIMING_ADVISORY`, `IMPORT_MISSING_2B`), each linking to its source (a reconciliation result / status record / exposure item), carrying its **urgency** (§19), the **reason** it exists, an assignee, a due/priority signal, and a **resolution state** (§22).
- **Why:** turning findings into an explicit, assignable worklist is what makes the product operational for a practice; typing actions lets the UI group and template them, and links-to-source keep every action explainable ("this exists because invoice X is `NOT_YET_REFLECTED` and time-critical").
- **Rejected:** a generic free-text task list (not explainable, not templatable, not measurable); auto-executing actions (the system recommends; humans act — constraint 1 spirit and no money movement).
- **Implications:** actions are **generated deterministically** from the four layers (a pure "recommend" step), then transition through human-driven states; generation is idempotent per (source, period) so re-runs update rather than duplicate.

### 21.2 Generation vs state — a clean split

- **What:** action **generation** is a deterministic function of the current layers; action **lifecycle** (assigned, in-progress, resolved, dismissed) is human-driven and event-logged (§22). Re-running analysis reconciles the generated set with the open set (closes actions whose basis disappeared, adds new ones), **without** clobbering human state on still-valid actions.
- **Why:** keeps recommendations fresh as data changes while respecting work already done — a CA who resolved something shouldn't see it resurrected because a job re-ran.
- **Rejected:** regenerating the whole action list each run (destroys assignees/progress); never regenerating (stale recommendations).
- **Implications:** a reconcile-on-regenerate rule with a documented merge policy (match on source+type+period); dismissed/resolved actions are remembered so they don't reappear unless the underlying facts materially change.

### 21.3 The `ai` module's role here is drafting, not deciding

- **What:** the LLM may **draft** the human-facing text of an action (e.g. a supplier follow-up email) from the structured action + reasons; it does not decide *whether* an action exists, its urgency, or any amount.
- **Why:** constraint 1 and P2 — assistive at the edge (compose/communicate), deterministic at the core (what to do and how urgent).
- **Rejected:** LLM deciding action existence/priority (authoritative decision — forbidden); no drafting help (misses a genuine, safe productivity win).
- **Implications:** drafted text is clearly editable by the user before sending; the action's data (type/urgency/amount) is never sourced from the model.

---

# 22. Resolution tracking

### 22.1 Every action has an auditable history

- **What:** an `action_events` table records the lifecycle of each action as an append-only event stream: created (with generating basis), assigned, status changes (`OPEN → IN_PROGRESS → RESOLVED`/`DISMISSED`), notes, and the **resolution type** (e.g. supplier filed and 2B now reflects it → status moves to `RESOLVED_RECOVERED`; or written off/reversed → `REVERSED`). Each event has actor + timestamp.
- **Why:** resolution is the payoff of the product and the thing a practice must be able to prove ("we chased this, here's when and what happened"). An event stream (not a mutable status column) preserves the full story for audit and for measuring recovered credit.
- **Rejected:** a single mutable `status` on the action (loses history, no accountability, can't compute cycle time or recovered totals); deleting resolved actions (destroys the audit trail).
- **Implications:** the current action state is a projection of its events; "recovered ITC" metrics (a key value story) are computed from resolution events; everything is attributable (§27).

### 22.2 Closing the loop with the layers

- **What:** resolving an action can trigger a targeted re-derivation of the affected invoice's status/exposure (e.g. after re-import shows the supplier filed), moving it to a terminal status and updating the exposure buckets — all recorded as a new computation, not an edit.
- **Why:** the user sees the effect of their work reflected honestly (exposure drops from "not-yet-reflected" to "available/recovered") with a traceable cause.
- **Rejected:** manually toggling status without recomputation (breaks determinism/traceability).
- **Implications:** resolution links to the recomputation run that confirmed it; recovered amounts are evidenced, not asserted.

---

# 23. Risk Center data flow

The Risk Center is a **read/query surface** over the four layers — it computes nothing itself.

### 23.1 Read model over the layers

- **What:** the Risk Center reads `itc_status_records`, `itc_exposure_snapshots`, `action_urgency`, `supplier_reliability`, and `risk_factors` for the active org+gstin+period, joined for display, with **server-side** ranking (by urgency, then exposure amount) and filtering (by status, bucket, supplier reliability, reason code).
- **Why:** all intelligence is precomputed and stored by the engines (§15–§20), so the Risk Center is a fast, deterministic query — no logic in the view means the same ranking everywhere and instant loads at MVP scale.
- **Rejected:** computing risk on read (slow, non-reproducible, duplicates engine logic); client-side ranking (authority leaks to the browser).
- **Implications:** dedicated read-model endpoints with the shared list/filter/sort contract (§4.3); `risk_factors` stores the per-item explainable contributors so the "Why" is always available without recomputation.

### 23.2 End-to-end flow

```
import (books, 2B, IMS)            §10–13
      ▼ (job)
normalize                          §14
      ▼ (job)
reconcile → runs + results         §15–16   [deterministic, versioned]
      ▼ (job, reads results + IMS + eligibility ruleset + supplier history)
derive layers:
   ITC status      §17
   exposure        §18   ──┐
   urgency         §19     ├─ stored, period-stamped, versioned, reason-bearing
   reliability     §20   ──┘
      ▼
generate actions (deterministic)   §21
      ▼
READ SURFACES:  Dashboard · Risk Center · Action Center · Reports   (query only)
      ▼
human resolves → action_events → targeted recompute → updated layers   §22
```

- **What:** a one-directional flow from import → deterministic compute → stored layers → read surfaces, with human resolution feeding a targeted recompute.
- **Why:** it makes the whole system a pipeline of pure, versioned computations feeding fast reads — exactly the "explainable and reproducible" posture the product requires.
- **Rejected:** bidirectional/on-read computation (breaks reproducibility and speed).
- **Implications:** every read surface can name the run/version behind its numbers; recompute is explicit and logged.

---

# 24. Background jobs

### 24.1 A durable task queue for heavy work

- **What:** a background worker system (Celery / RQ / Dramatiq — one, chosen for solo-dev simplicity) with **Redis** as broker, running: import parsing, normalization, reconciliation, layer derivation, report generation, and notification sending. The API enqueues; workers execute; progress/results are tracked in a `job_runs` table and surfaced to the UI.
- **Why:** these operations are too slow for a request (a period can hold thousands of rows); async workers keep the API responsive and satisfy the UX's "async with progress" contract. Reusing Redis (already present for cache) avoids adding infrastructure (P7).
- **Rejected:** running heavy work in-request (timeouts, blocked event loop); a separate managed queue service (extra cost/ops before need); a bespoke thread pool (loses durability/retries/visibility).
- **Implications:** jobs must set their **tenant context** (§7) for the org they process; jobs are **idempotent** and safe to retry; `job_runs` records status/progress/errors for observability (§29) and drives the UI progress indicator.

### 24.2 Job design rules

- **What:** every job is idempotent (safe re-run), carries `(org_id, gstin_id, period, correlation_id)`, records start/finish/error in `job_runs`, and uses bounded retries with backoff; long jobs report incremental progress.
- **Why:** determinism/reproducibility extend to jobs — a retried reconciliation must not double-write or leak across tenants; progress reporting is required by the UX.
- **Rejected:** fire-and-forget jobs (no visibility, no safe retry); unbounded retries (poison-message storms).
- **Implications:** a common job wrapper in `platform` enforces tenant-context set/reset, logging, correlation IDs, and retry policy; failures surface as actionable UI states, not silent gaps.

### 24.3 Scheduling (light, in V1)

- **What:** a scheduler (e.g. Celery beat / equivalent) handles periodic light tasks — deadline/time-critical recomputation, notification digests, retention jobs (§31/§37). No live-GSTN polling in V1.
- **Why:** time-critical exposure and deadline reminders need a clock-driven nudge; keeping the schedule minimal avoids premature complexity.
- **Rejected:** a heavy workflow-orchestration engine (over-engineering for a handful of periodic tasks).
- **Implications:** scheduled tasks are the same idempotent, tenant-aware jobs, just triggered on a cron.

---

# 25. File storage

### 25.1 An object-storage abstraction from day one

- **What:** all uploaded files (purchase registers, 2B files, generated report exports) go to **object storage behind an interface** (`ObjectStore`), with **MinIO** (S3-compatible) in dev and an **India-region S3-compatible bucket** in production. `uploaded_documents` holds metadata (org, gstin, period, kind, checksum, size, storage key, uploader, `data_source`); the bytes live in the object store, never in Postgres.
- **Why:** an interface keeps us provider-agnostic (swap MinIO ↔ managed S3 without code change) and India-region storage supports data-residency/DPDP expectations (§31). Keeping bytes out of the DB keeps backups and queries lean.
- **Rejected:** storing files in Postgres (bloats DB/backups, poor fit); coupling directly to one vendor SDK (lock-in, harder local dev); local disk in production (no durability, breaks multi-instance).
- **Implications:** a single storage interface used everywhere; access via **short-lived signed URLs** (no public buckets); checksums enable dedup/integrity; retention/deletion honour §31/§37.

### 25.2 Access, integrity, isolation

- **What:** files are private; downloads/uploads use time-limited signed URLs scoped to the authorized principal; keys are namespaced by `org_id`; checksums verify integrity; server-side encryption at rest is on.
- **Why:** files contain sensitive financial data — isolation and least-exposure apply to blobs just as to rows.
- **Rejected:** public/unsigned URLs (leak vector); shared unnamespaced keys (cross-tenant risk).
- **Implications:** the storage key layout encodes tenancy; signed-URL issuance is authorized like any tenant read; blob deletion is part of retention.

---

# 26. Notifications

### 26.1 In-app first, email for the few that must leave the app

- **What:** a `notifications` table drives an **in-app** notification centre (new critical items, completed jobs, resolution updates); **email** (the one external send in V1) is reserved for things that must reach the user when they're away — critical time-critical deadlines, import failures, weekly digests. Channels are abstracted behind a `Notifier` interface.
- **Why:** most signals belong in-app next to the work; email is for genuine "act even if you're not logged in" moments. An interface leaves room for WhatsApp/SMS later (fenced future) without reworking callers.
- **Rejected:** email-for-everything (noise, unsubscribes, deliverability cost); no email (misses deadline-critical nudges — a core value); building WhatsApp/SMS in V1 (integration/cost before PMF).
- **Implications:** notifications are generated by the same deterministic layers (urgency/deadlines) and are explainable ("because ₹X is time-critical, window closes in N days"); user-level notification preferences; sending runs as an idempotent job (§24) to avoid duplicate emails on retry.

### 26.2 Tenant-safe, preference-driven, quiet by default

- **What:** notifications are strictly scoped to the recipient's authorized orgs; frequency is digest-biased with per-type opt-in for real-time; nothing is sent without a clear, explainable trigger.
- **Why:** a practice managing many clients would drown in per-event email; digests + only-critical-real-time respect attention (and the UX's calm, professional tone).
- **Rejected:** per-event email blasts (alarm fatigue); cross-org leakage in a digest (isolation breach).
- **Implications:** digest composition queries only `allowed_org_ids`; preferences stored per user; templates render from structured reasons (no LLM-invented content in compliance-sensitive alerts).

---

# 27. Audit logging

### 27.1 An append-only audit trail for sensitive events

- **What:** an `audit_logs` table records security- and money-relevant events append-only: logins/MFA, permission/role changes, data imports, reconciliation runs, **human overrides of engine results**, IMS decisions, action resolutions, exports, and data deletions. Each entry: actor, org scope, action, target ref, before/after summary where meaningful, timestamp, correlation ID.
- **Why:** a compliance product must be able to answer "who did what, when, and on what basis." Overrides and IMS/resolution decisions especially must be attributable — they affect ITC and carry professional responsibility.
- **Rejected:** logging only to application logs (not queryable, not tamper-resistant, mixed with debug noise); no audit (indefensible for a financial tool).
- **Implications:** audit writes are part of the same transaction as the sensitive change where feasible (so they can't be silently skipped); logs are immutable (append-only, no update/delete via the app); retention aligns with §31/§37.

### 27.2 Audit vs observability are different systems

- **What:** `audit_logs` (business/security facts, durable, in Postgres, tenant-scoped) is distinct from operational logging/metrics (§29).
- **Why:** they have different audiences, retention, and access controls — conflating them makes both worse (audit buried in debug logs; logs bloated with business data).
- **Rejected:** one log to rule them all (poor for both compliance and ops).
- **Implications:** two paths, two retention policies, two access models; correlation IDs let you cross-reference when needed.

---

# 28. Error handling

### 28.1 One error contract, honest states

- **What:** a single error model across the API: a consistent problem shape (`type`/code, human message, correlation ID, field-level details for validation) with mapped HTTP statuses; domain errors (validation, not-found, forbidden, conflict, insufficient-data) are explicit types, not generic 500s. **"Insufficient data" is a first-class response**, not an error to be hidden.
- **Why:** predictable errors let the SPA render precise, actionable messages (UX requires directional error/empty states); surfacing insufficient-data honestly (constraint 5) is an error-handling decision as much as a data one.
- **Rejected:** ad hoc error responses per endpoint (client can't handle uniformly); swallowing errors / defaulting to zero (dishonest, constraint 8); leaking stack traces (security).
- **Implications:** an exception-to-response mapper in the API layer; domain exceptions carry codes the UI knows; every error response includes a correlation ID that ties to logs (§29) for support.

### 28.2 Fail safe in the money path

- **What:** in ingestion/reconciliation, a bad row **fails that row** (collected, surfaced) without corrupting the run; a failed job leaves the prior good state intact and reports the failure; partial results are labelled partial, never presented as complete.
- **Why:** correctness over completeness — a wrong-but-confident total is the worst outcome (P1/P8).
- **Rejected:** aborting whole imports on one bad row (poor UX); proceeding with silently-dropped rows (hidden data loss).
- **Implications:** row-level error capture (§11.3), idempotent retryable jobs (§24), and explicit partial/insufficient states throughout.

---

# 29. Observability and logging

### 29.1 Structured logs, correlation, and just-enough metrics

- **What:** **structured (JSON) logging** with a **correlation/request ID** propagated from API through jobs; key logs carry `org_id`/`gstin`/`period`/`run_id` (no sensitive financial *values* in logs — identifiers/counts only). Lightweight metrics on the things that matter for a solo-dev MVP: job durations/failures, reconciliation run counts/sizes, import success rates, API latency/error rates. Health/readiness endpoints for the app and workers.
- **Why:** when something's wrong across API + workers + DB, correlation IDs are what make it debuggable by one person; structured logs are queryable; a small, purposeful metric set catches the real failure modes (stuck jobs, failing imports) without a heavy observability stack.
- **Rejected:** unstructured `print` logging (ungreppable, useless at 2am); a full metrics/tracing platform on day one (operational overhead beyond MVP need — add when scale/complexity justifies, §39); logging raw money/PII (privacy risk, §31).
- **Implications:** a logging setup in `platform` (correlation, redaction of sensitive fields); `job_runs` doubles as operational visibility for background work; error correlation IDs (§28) tie user-facing failures to logs; alerting can start as simple threshold checks on the few metrics.

### 29.2 Redaction & privacy in telemetry

- **What:** logs and metrics never contain invoice-level money values, GSTINs beyond what's needed to trace, or personal data; sensitive fields are redacted at the logging boundary.
- **Why:** telemetry is a common accidental leak of exactly the data this product must protect (§31).
- **Rejected:** logging full payloads for convenience (privacy/compliance risk).
- **Implications:** a redaction policy in the log formatter; reviews check that new logs don't smuggle sensitive values.

---

# 30. Security architecture

Security here is layered on top of the isolation (§7) and authn/authz (§8) already established; this section covers the transport, input, and operational hardening that protects a system holding many businesses' financial data.

### 30.1 Threat model (what we are actually defending)

- **What:** the primary threats are (a) **cross-tenant data exposure** (one firm/client seeing another's data), (b) **account takeover** (credential theft → access to many clients' financials), (c) **injection/abuse** at the API and import boundaries, and (d) **data exfiltration** via files/exports. Everything below maps to one of these.
- **Why:** naming the threats keeps a solo dev's limited security effort aimed at what would actually hurt KarSetu, rather than generic checklists.
- **Rejected:** an untargeted "do all the security things" approach (spreads effort thin, misses the crown jewels — tenant data and accounts).
- **Implications:** tenant isolation (§7) and account security (§8, MFA) are the two highest-priority controls; import and export are treated as trust boundaries.

### 30.2 Transport, headers, and the browser surface

- **What:** TLS everywhere (HTTPS only, HSTS); secure response headers (a strict Content-Security-Policy for the SPA, `X-Content-Type-Options`, `Referrer-Policy`, frame-ancestors deny); cookies `httpOnly`+`Secure`+`SameSite`; **CSRF tokens** on state-changing requests (required because auth is cookie-based, §8.1); CORS locked to the app origin.
- **Why:** these close the common browser-side attack paths (token theft, clickjacking, CSRF, mixed content) cheaply and are expected of a compliance-grade app.
- **Rejected:** permissive CORS / no CSP (broadens XSS/CSRF blast radius); storing session tokens in JS-accessible storage (already rejected in §8.1 — XSS exfiltration).
- **Implications:** a security-headers + CORS + CSRF setup in the API layer applied globally; the SPA is served with a CSP that permits only its own bundle and the API origin.

### 30.3 Input validation, injection, and abuse resistance

- **What:** all input validated by Pydantic schemas (§4.4); **parameterized queries only** (no string-built SQL — the ORM/query builder enforces this); file uploads validated by type/size and parsed defensively (§11–12); **rate limiting** (via Redis) on auth and expensive endpoints; request size limits.
- **Why:** prevents SQL injection, malformed-input crashes, upload-based abuse, and brute-force/credential-stuffing on login — the realistic API-boundary threats.
- **Rejected:** trusting client-side validation (bypassable); unbounded uploads/requests (DoS and cost risk); hand-built SQL (injection risk — also disallowed by §6/§4 conventions).
- **Implications:** validation is mandatory at the boundary; a shared rate-limit utility in `platform`; import parsers assume hostile files (no formula execution, no external entity expansion).

### 30.4 Encryption and secrets posture

- **What:** encryption in transit (TLS) and at rest (DB volume + object-store server-side encryption, §25); application secrets never in code (§33); passwords hashed with **Argon2id as the default password hashing algorithm; bcrypt only if a vetted authentication library requires it** (§8.1); signed, short-lived URLs for files (§25.2).
- **Why:** defence in depth for data at rest and in motion; assumes the storage or DB medium could be compromised.
- **Rejected:** app-level field encryption of all financial data in V1 (heavy key-management burden, breaks query/reconciliation on those fields, over-engineering for the MVP threat model) — revisited only if a specific requirement appears (§39).
- **Implications:** rely on managed at-rest encryption + strict access control + isolation now; keep the door open for targeted field encryption (e.g. specific PII) later without a rewrite.

### 30.5 Dependency and operational hygiene

- **What:** pinned dependencies with automated vulnerability scanning (e.g. dependency audit in CI); least-privilege credentials for DB/storage; regular patching; principle of least privilege for any operational access; no shared admin god-account over tenant data (§8.3, break-glass only).
- **Why:** a solo dev's realistic attack surface includes vulnerable dependencies and over-privileged credentials; automation covers what one person can't watch manually.
- **Rejected:** manual, ad hoc dependency updates (things rot and get exploited); broad service credentials (blast radius).
- **Implications:** CI runs dependency + basic SAST checks; secrets and DB roles are scoped narrowly; a documented, audited break-glass path replaces any standing super-admin.

---

# 31. Data privacy

KarSetu processes sensitive financial and personal data of Indian businesses; privacy is both a legal obligation (India's **DPDP Act, 2023**) and a trust requirement. *(Specific DPDP operational obligations = verify with counsel; the architecture is built to support them.)*

### 31.1 Data-residency and classification

- **What:** production data (DB, object storage, backups) **will be hosted in an India region as a product/security policy and customer-trust decision**. This is **not** represented as a blanket DPDP data-residency requirement; applicable cross-border-transfer and localization requirements **must be verified with legal counsel as the relevant DPDP provisions come into force**. Data is classified into (a) **financial/business** data (invoices, 2B, ITC figures), (b) **personal** data (user names, emails, phone), and (c) **operational** (logs, metrics — redacted of the above, §29.2).
- **Why:** India-region hosting is a deliberate trust and security posture that reassures CA-firm buyers whose clients expect their data to stay in-country; it is chosen as policy rather than asserted as a general legal mandate. Classification tells us what to protect, redact, retain, and delete.
- **Rejected:** convenience hosting in an arbitrary region (buyer objection, and potential — to-be-verified — cross-border-transfer exposure); treating all data uniformly (over- or under-protecting).
- **Implications:** region is a deployment constraint (§36); classification drives the retention (§31.3), redaction (§29.2), and encryption (§30.4) rules.

### 31.2 Data minimization and purpose limitation

- **What:** collect only what the product needs (books, 2B, IMS, identities for auth); no collection of data unrelated to ITC/reconciliation; the `ai` module receives only the **minimum** context needed and never the whole dataset (§40).
- **Why:** minimization reduces both breach impact and DPDP surface; it's also aligned with the product being a focused ITC tool, not a data hoarder.
- **Rejected:** "collect everything, decide later" (privacy and compliance liability).
- **Implications:** schemas hold purpose-relevant fields; any new personal field must justify its purpose; AI context is scoped and logged (§40).

### 31.3 Retention, deletion, and data-subject requests

- **What:** defined retention windows per data class; **soft-delete** for tenant data with a scheduled **hard-delete/retention job** (§24/§37); the architecture supports **export and deletion** of a tenant's/user's data to satisfy DPDP data-principal rights; deletion cascades to object storage (§25) and is audit-logged (§27).
- **Why:** DPDP grants rights (correction, erasure) and expects defined retention; a CA offboarding a client must be able to remove that client's data cleanly.
- **Rejected:** indefinite retention (liability, DPDP conflict); hard-delete-on-click with no grace/audit (accidental irreversible loss, no trail).
- **Implications:** retention policy is config-driven; deletion is a first-class, audited operation that spans DB rows + blobs; "delete a client org" is a supported, traceable flow.

### 31.4 Consent, processor role, and disclosure

- **What:** the architecture records the basis on which data is held (e.g. the firm acts for its client; KarSetu is a processor on the firm's behalf) and keeps the boundaries clear in the data model (firm ↔ org ownership, §9); no selling/secondary use of tenant data; no tenant data used to train external models (§40).
- **Why:** DPDP and buyer trust require clarity on who controls the data and that it isn't repurposed — especially important given the AI features.
- **Rejected:** ambiguous data ownership (compliance and trust risk); using client data to train models (a trust breach for a compliance product — explicitly disallowed, §40).
- **Implications:** ownership/relationship is explicit in the hierarchy (§9); an internal data-handling policy is reflected in access controls (§8) and the AI boundary (§40); disclosures are supportable from the model.

---

# 32. API versioning

### 32.1 URI versioning at `/v1`

- **What:** the REST API is versioned in the path (`/v1/...`) from day one; the current and only version in this document is **v1**.
- **Why:** the SPA and API ship together now, but a versioned prefix costs nothing today and prevents a painful retrofit if a third-party/API consumer or a breaking change appears later. It's the simplest scheme for a solo dev and for Codex to follow.
- **Rejected:** header/media-type versioning (more complex to implement, test, and debug for no MVP benefit); no versioning (a breaking change would force coordinated FE/BE lockstep forever, or break clients).
- **Implications:** all routes live under `/v1`; the OpenAPI document (§4.3) is the v1 contract; internal refactors that don't change the contract don't bump the version.

### 32.2 Compatibility rules

- **What:** within `v1`, changes must be **backward-compatible** (add fields/endpoints, don't remove or repurpose); a genuinely breaking change introduces `/v2` running alongside `/v1` during a migration window; enums (the controlled vocabulary) are extended additively with the client tolerating unknown values gracefully.
- **Why:** the controlled vocabulary will grow (new reason codes, statuses); additive evolution keeps the FE/BE contract stable and avoids flag-day deploys.
- **Rejected:** silently changing field meanings/enum semantics within a version (breaks clients unpredictably — the worst kind of change).
- **Implications:** a documented compatibility policy; new vocabulary values are additive and the SPA handles unknown enum members without crashing; version bumps are deliberate and rare.

---

# 33. Configuration and secrets

### 33.1 Config via environment, secrets via a secret store

- **What:** all configuration comes from **environment variables** validated at startup (a typed settings object); **secrets** (DB credentials, object-store keys, email API key, session signing key, LLM API key) come from the platform's **secret manager** (or injected env in the container), **never** committed to the repo; per-environment config (dev/staging/prod) is explicit and separate.
- **Why:** twelve-factor config keeps the same image running everywhere with different env; a secret store keeps credentials out of source control (a common, damaging leak); startup validation fails fast on misconfiguration rather than at first use.
- **Rejected:** config/secrets in code or committed `.env` files (leak risk, can't vary by environment); a heavyweight config service (over-engineering for one app).
- **Implications:** a single validated settings module in `platform`; `.env.example` documents required keys (values blank); the app refuses to start if a required secret/config is missing; secret rotation is possible without code changes.

### 33.2 Ruleset and engine configuration are versioned config, not secrets

- **What:** reconciliation tolerances, eligibility rules, deadline rules, and reliability thresholds are **versioned application config** (`ruleset_version`, §6/§15), stored/managed distinctly from secrets and from code so they can evolve and be CA-reviewed.
- **Why:** these are product logic that changes with GST rules and must be traceable per computed row (P6) — treating them as versioned config (not hard-coded constants or secrets) is what makes results reproducible and auditable.
- **Rejected:** hard-coding tolerances/rules in engine code (can't version or explain per-row; forces a deploy for a rule tweak); putting them in the secret store (wrong tool; they're not secrets and need history/review).
- **Implications:** rulesets are loaded as versioned config passed into the pure engines; changing a rule bumps the version and is recorded on all rows it produces; a CA can review the active ruleset.

---

# 34. Testing architecture

Testing is not optional here — it is the mechanism that lets a **solo developer** trust a money-critical, compliance-facing system and lets Codex change it safely.

### 34.1 The test pyramid, weighted to the deterministic core

- **What:** heavy **unit testing of the pure domain layer** (normalization, reconciliation ladder, ITC status, exposure, urgency, reliability) with fixture inputs and golden expected outputs; **integration tests** for repositories, RLS, and API endpoints against a real Postgres; a **thin end-to-end** layer for the critical flows (import → reconcile → risk → action → resolve).
- **Why:** the engines are pure functions — the highest-ROI place to test exhaustively, and where correctness matters most (P1). Because they take no I/O, they're trivial to test deterministically with adversarial fixtures. Integration tests cover the parts unit tests can't (RLS, SQL, serialization).
- **Rejected:** UI-heavy E2E as the primary strategy (slow, brittle, tests the least-risky layer most); mocking the database in integration tests (would not catch RLS or SQL bugs — the risky parts).
- **Implications:** golden-file tests for engine outputs (including reason payloads) double as living documentation of behaviour; a real Postgres (containerized) is used in tests so RLS is exercised.

### 34.2 Release-blocking guardrails

- **What:** three suites **must pass to release**: (1) **tenant-isolation** tests (§7.4 — cross-tenant read/write denied at app and RLS layers), (2) **money-integrity** tests (no float anywhere in the money path; paise arithmetic exact; rounding rule honoured), and (3) **determinism/reproducibility** tests (same inputs + ruleset ⇒ identical results, including reasons and versions).
- **Why:** these three map directly to the non-negotiable constraints (isolation, integer paise, deterministic/explainable). Making them release-blocking turns the constraints into enforced invariants rather than intentions.
- **Rejected:** treating these as ordinary tests among many (they'd erode under time pressure — they must be gates).
- **Implications:** CI fails the build if any guardrail suite fails; a schema/lint check asserts no floating money columns/types; determinism tests re-run engines twice and diff outputs.

### 34.3 Practical testing conventions for a solo dev

- **What:** fast unit tests run on every change; integration/E2E run in CI; realistic **fixture datasets** (messy purchase registers, real-shaped 2B JSON, IMS scenarios, multi-GSTIN orgs) are maintained as first-class assets; property-based tests where valuable (e.g. paise arithmetic, normalization idempotence).
- **Why:** good fixtures are the fastest way for one person to reproduce real bugs; property tests catch edge cases hand-written cases miss (odd invoice numbers, boundary tolerances).
- **Rejected:** hand-mocking data per test (drifts from reality); no shared fixtures (every test reinvents data).
- **Implications:** a curated fixtures library lives in the repo; tests are the reference for how the engines behave; Codex extends fixtures when adding rules.

---

# 35. Development environment

### 35.1 One-command, containerized local stack

- **What:** the full stack runs locally via **Docker Compose**: the FastAPI app, a worker, PostgreSQL, Redis, and **MinIO** as a **local-development/test-only** S3-compatible object store. This mirrors the production *topology* (§2/§36), but **production uses the selected managed S3-compatible object-storage provider (India region, §25/§31.1) — never MinIO**. A single command brings it up; migrations and seed data load automatically; a `.env.example` documents required config (§33).
- **Why:** a solo dev must be able to start, reset, and reason about the whole system in one place; matching prod topology locally (same Postgres, same object-store API via MinIO) means "works on my machine" actually predicts production and RLS/queue behaviour is exercised early.
- **Rejected:** installing services natively per machine (fragile, inconsistent, painful to reset); a stripped local setup that omits workers/object storage (hides queue/storage bugs until prod); developing against a shared remote DB (slow, unsafe, no isolation).
- **Implications:** Compose is the canonical dev environment; seed data creates ≥2 firms/orgs so tenant isolation is visible in development; the same images/config shape are reused in deployment (§36).

### 35.2 Developer workflow and quality gates

- **What:** formatting/linting (Python + TS), type checking (mypy/TS strict), the **import-linter** enforcing module boundaries (§5/§D), and the test suites (§34) all run via pre-commit and in CI; the OpenAPI spec and TS client types are generated from the backend so the FE/BE contract can't silently drift.
- **Why:** automated gates are how one person keeps quality high without a review team; boundary and type enforcement prevent the modular monolith from decaying into a big ball of mud; generated types keep the SPA and API in lockstep.
- **Rejected:** manual style/boundary discipline (erodes under solo time pressure); hand-written API client types (drift from the backend, runtime surprises).
- **Implications:** CI is the safety net (lint, types, boundaries, tests, dependency scan §30.5); a broken boundary or a float in the money path fails the build; contract types are a build artifact, not hand-maintained.

### 35.3 Reproducible setup for Codex

- **What:** the repo is self-documenting for an agent: `.env.example`, Compose, migrations, seed data, a fixtures library, and a top-level README/CONTRIBUTING describing how to run, test, and the frozen decisions (§F). Config is validated at startup so a misconfigured environment fails loudly.
- **Why:** Codex (and any future contributor) should be able to stand the system up and run the guardrails without tribal knowledge; the frozen-decisions list prevents an agent from "helpfully" changing an invariant.
- **Rejected:** undocumented setup / knowledge in one person's head (unrecoverable, un-automatable).
- **Implications:** environment reproducibility is part of the deliverable; the frozen-decisions doc (§F) is where Codex looks before changing architecture.

---

# 36. Deployment architecture

Deployment must be something **one person can operate confidently**: few moving parts, reproducible, and matching the local stack (§35) so behaviour is predictable. It reuses the topology from §2 — one app image, one worker image, managed data services — in an India region (§31.1).

### 36.1 Container-based deploy of two images, managed backing services

- **What:** the system deploys as **two container images from one codebase** — the **API** (FastAPI) and the **worker** — behind a TLS-terminating reverse proxy/load balancer, with **managed PostgreSQL**, **managed Redis**, and a **managed S3-compatible object store** (the production provider from §25/§31.1, never MinIO) as backing services. All in an **India region**. Deployment is driven by CI/CD from the main branch after the release-blocking guardrails (§34.2) pass.
- **Why:** two images keep the modular monolith a single deployable unit (P3) while separating interactive (API) from heavy (worker) workloads so a large reconciliation never degrades request latency. Using **managed** Postgres/Redis/storage offloads backups, patching, and availability to the provider — the highest-leverage decision for a solo dev, who cannot babysit self-hosted stateful infrastructure.
- **Rejected:** (a) **Kubernetes** — operational complexity far beyond MVP need (P7); rejected until a measured scaling/orchestration requirement exists (§39). (b) **Self-managed Postgres/Redis on a VM** — makes the solo dev responsible for backups, failover, and patching, which is exactly the risk managed services remove. (c) **Serverless functions** — cold starts, awkward long-running reconciliation jobs, and harder tenant-context/RLS plumbing (already rejected in §2). (d) **Bundling the worker into the API process** — heavy jobs would block request handling.
- **Implications:** the platform is a container host / lightweight PaaS that can run two long-lived services + scheduled jobs; the same image runs in staging and prod with config-only differences (§33); scaling in V1 is "run more API/worker containers and size the managed DB up" (§39). A single reverse proxy handles TLS, HSTS, and routing the SPA's static assets alongside the `/v1` API (same origin, §3.1).

### 36.2 Environments and release flow

- **What:** three environments — **dev** (local Compose, §35), **staging** (production-like, seeded with synthetic data), **production** (India region, real tenant data). Migrations run automatically as a **gated deploy step** (§6.4); a deploy is: build image → run tests + guardrails (§34.2) → apply migrations → roll out API + worker → health-check (§29.1).
- **Why:** a staging mirror lets a solo dev catch migration/RLS/queue problems before they touch client data; gating deploys on the guardrail suites turns the non-negotiable constraints (isolation, integer paise, determinism) into a deploy barrier, not just a CI nicety.
- **Rejected:** deploying straight to prod with no staging (unacceptable for a system holding financial data); manual migration application (drift, human error — already rejected in §6.4).
- **Implications:** synthetic multi-firm/multi-org seed data exists for staging (never real client data); a failed guardrail suite blocks the release; migrations must be safe to apply during rollout (expand-then-contract for schema changes so old and new app versions briefly coexist).

```
 main (green: tests + §34.2 guardrails pass)
      ▼
 build 2 images (api, worker)  ──▶  push to registry
      ▼
 STAGING: apply migrations → deploy → health check → smoke (synthetic data)
      ▼   (manual promote)
 PRODUCTION (India region): apply migrations (expand) → roll out api+worker
      → health/readiness (§29.1) → contract-phase migration if needed
      ▼
 managed:  PostgreSQL   Redis   S3-compatible object store   (all India region)
```

### 36.3 Configuration and zero-secret images

- **What:** images contain **no secrets and no environment-specific config**; everything comes from injected env / the secret manager at run time (§33). The reverse proxy enforces HTTPS and the security headers/CSP/CORS from §30.2.
- **Why:** the same artifact promoted dev→staging→prod is what makes deploys reproducible and rollbacks trustworthy; keeping secrets out of images avoids the most common credential leak.
- **Rejected:** baking config/secrets into images per environment (leak risk, non-reproducible, defeats promotion).
- **Implications:** rollback is "redeploy the previous image tag"; secret rotation needs no rebuild; config validation fails the container fast on startup if something required is missing (§33.1).

---

# 37. Backup and recovery

The system is a financial system of record; losing or corrupting tenant data — or being unable to prove its history — is an existential failure. Recovery is designed to be **simple enough that a solo dev will actually test it**.

### 37.1 What is backed up, and how

- **What:** three data stores, each with a defined backup:
  - **PostgreSQL** — automated daily snapshots **plus point-in-time recovery (PITR)** via continuous WAL archiving (a managed-service feature, §36.1). This is the primary, authoritative backup.
  - **Object storage** — durable by design; **versioning enabled** so overwritten/deleted files are recoverable within a retention window.
  - **Rulesets/config** — versioned in source control (§33.2), so engine/ruleset versions referenced by stored rows can always be reconstructed.
- **Why:** PITR is what lets us recover from *logical* corruption (a bad migration, a buggy job) — not just hardware loss — by restoring to a moment **before** the damage. Object versioning protects the file provenance the audit trail relies on. Because every computed row records its `engine_version`/`ruleset_version` (P6), a DB restore plus source-controlled rulesets fully reconstitutes reproducible state.
- **Rejected:** (a) daily-snapshot-only with no PITR (a bug at 2pm loses up to a day and can't target "just before the corruption"); (b) backing up files into Postgres to "keep one backup" (already rejected in §25 — bloat); (c) home-grown backup scripts on self-managed infra (fragile — the reason §36 chose managed services).
- **Implications:** RPO/RTO are modest and explicit for the MVP — target **RPO ≤ ~15 min** (WAL-based) and **RTO of a few hours** (restore + verify), sufficient for the user base and honest about solo-dev capacity; backups inherit India-region residency (§31.1); `audit_logs` (§27) are backed up with the DB so the trail survives recovery.

### 37.2 Restore is a tested procedure, not a hope

- **What:** a **documented, periodically rehearsed restore drill** — restore the latest backup (and a PITR target) into an isolated environment, run schema/integrity checks and the tenant-isolation + money-integrity guardrails (§34.2) against the restored data, and confirm counts/checksums.
- **Why:** an untested backup is a liability, not an asset; rehearsing catches the "the backup existed but couldn't be restored / RLS didn't reattach / object keys were orphaned" failures while they're cheap.
- **Rejected:** assuming managed backups "just work" without ever restoring (the classic disaster); manual, undocumented recovery (unrepeatable under pressure by one person).
- **Implications:** a restore runbook lives with the repo; drills verify that RLS policies, the org-scope mechanism (§7.2), and object-store references all survive a restore; DB↔object-store consistency (no orphaned/missing blobs) is part of the check.

### 37.3 Data integrity, retention, and destructive-change safety

- **What:** destructive migrations require an explicit pre-change **backup checkpoint** (§6.4); soft-delete + scheduled hard-delete (§31.3) governs retention so recovery windows and privacy deletion coexist; append-only `audit_logs` and immutable reconciliation runs/results (§16.2) mean history is recoverable, not overwritten.
- **Why:** most real data loss is *self-inflicted* (a bad migration or job), so the guardrail is a checkpoint before risk; append-only computed history means a restore rebuilds an explainable past, not a mutated one (P6).
- **Rejected:** hard-delete without a recovery grace window (accidental irreversible loss — already rejected in §31.3); mutating computed rows in place (would make restored numbers unexplainable).
- **Implications:** retention windows are configured per data class and reconciled with backup retention so a "deleted" tenant is gone from backups after the window too (DPDP alignment, §31.3); a checkpoint precedes any schema contraction.

---

# 38. Performance considerations

Performance is scoped to the **real MVP load** (P7), not a hypothetical one: tens of firms, hundreds of GSTINs, and on the order of **hundreds to low-thousands of documents per GSTIN per period**. The goal is snappy interactive reads and heavy work that never blocks the UI — achieved with design, not extra infrastructure.

### 38.1 The interactive path stays fast by pushing heavy work off it

- **What:** all expensive operations (parsing, normalization, reconciliation, layer derivation, report generation) run in **background workers** (§24); the API serves **precomputed, stored** results (the four layers, §17–§20) via read-model queries (§23). Read surfaces (Cockpit, Risk Center, Action Center) are therefore **query-only** and fast.
- **Why:** the single biggest performance lever is architectural — because risk/exposure/urgency are computed once by the engines and stored (with versions), the hot read paths are simple indexed queries, not recomputation. This is what delivers the UX's 30-second-comprehension goal at MVP scale without caching gymnastics.
- **Rejected:** computing risk on read (slow and non-reproducible — already rejected in §23.1); doing reconciliation in-request (timeouts — rejected in §4.2).
- **Implications:** perceived performance depends on job responsiveness + read-query efficiency, so both get attention below; the UI shows async progress (§24) for the heavy operations rather than blocking.

### 38.2 Query and data-access efficiency

- **What:** deliberate indexing on the known access patterns — `(org_id, gstin_id, period)` and status/urgency composites (§6.5); **server-side pagination, filtering, and sorting** with the shared list contract (§4.3) plus client-side virtualization (§3.4); **connection pooling** sized for the API + worker concurrency; explicit avoidance of N+1 (batch/join in repositories); **keyset/cursor pagination** for large result sets.
- **Why:** the dominant query is "one org, one GSTIN, one period, filtered by status/urgency," so the composite indexes make lists near-instant; server-side paging keeps payloads and the DOM bounded even for a period with thousands of results; pooling prevents connection exhaustion when workers and API contend.
- **Rejected:** returning whole result sets to the client to filter/sort (already rejected in §3.4 — leaks authority and doesn't scale); indexing speculatively everywhere (write amplification — rejected in §6.5); offset pagination for deep pages (slows on large offsets).
- **Implications:** index additions are driven by observed query plans (§6.5) and ship as migrations; the `org_id`-leading indexes also complement RLS (§7); the list contract is consistent so the SPA's grid behaves identically everywhere.

### 38.3 Batch processing and cheap arithmetic

- **What:** reconciliation and layer derivation process a period's rows in **memory-bounded batches** inside a worker (streaming through the deterministic ladder, §15.2), writing results in bulk within a transaction; monetary math is **integer paise** (P5), which is both exact and computationally cheap.
- **Why:** batching keeps memory flat regardless of period size and lets a single worker handle realistic volumes comfortably; integer arithmetic avoids both float error (correctness) and any decimal-library overhead.
- **Rejected:** loading an entire period into memory unbounded (fine at MVP size but a latent failure — bounded batching is barely more effort and safe); floating/decimal money (correctness first, and float is disqualified — P5).
- **Implications:** engines operate on batches of plain data structures (consistent with their purity, §4.1); bulk writes are transactional so a run is all-or-nothing per its result set (§16.2); jobs report incremental progress (§24.2).

### 38.4 Caching — used sparingly and only where safe

- **What:** **Redis** (already present, §24) caches a few expensive, tenant-scoped read aggregates (e.g. Cockpit roll-ups across a firm's orgs) with **short TTLs and explicit invalidation on recompute**; individual invoice/result reads are **not** cached (they're already fast indexed lookups). Cache keys are namespaced by `org`/scope.
- **Why:** the Cockpit's cross-org aggregation is the one read that touches many orgs; a short-TTL cache smooths it without risking staleness of the money numbers. Caching little else keeps invalidation trivial — the enemy of a solo dev is a stale-cache bug in a compliance figure.
- **Rejected:** aggressive caching of computed financial figures (stale ITC numbers are a trust failure); no caching at all (the multi-org Cockpit would repeat heavy aggregation); caching across tenants (isolation risk — cache keys are always scoped).
- **Implications:** cache entries carry the `run_id`/version they reflect and are invalidated when a new run supersedes them; anything cached is derivable and safe to lose; the correctness-over-performance principle (P1) governs every caching choice.

---

# 39. Scalability path

Scaling is **staged and demand-driven** (P7): each step is taken only when a **measured** signal justifies it, and each is chosen to preserve the modular monolith as long as possible. The point of this section is to show the path exists — not to build any of it now.

### 39.1 The ordered ladder (climb only as far as the metrics force you)

- **What:** a fixed order of moves, cheapest and least-disruptive first:

```
Step 0  MVP baseline: 1 managed Postgres, 1 Redis, N api + M worker containers   ← we are here
Step 1  Scale vertically: size up the managed DB / containers                    (buys a lot, ~zero code)
Step 2  Scale out stateless tiers: more api + worker replicas; tune pooling      (monolith unchanged)
Step 3  Read replicas: route heavy read-model/report queries to a replica         (config, not redesign)
Step 4  Isolate workloads: dedicated worker pools/queues per job class            (still one codebase)
Step 5  Partition hot tables by period/org (Postgres partitioning)                (schema, not sharding)
Step 6  Introduce an analytics/reporting store if reporting load competes with OLTP
Step 7  LAST RESORT: extract one module (e.g. ingestion) into a service — only    (P3 boundary already
        with a specific, justified, measured need                                  makes this possible)
```

- **Why:** each early step yields large headroom for little effort because the architecture already separates stateless app tiers from managed stateful services (§36) and interactive reads from background compute (§38.1). The module boundaries (§5) mean that *if* extraction is ever needed, a module can be lifted out along an existing seam rather than through a rewrite.
- **Rejected:** **microservices, Kubernetes, sharding, event-sourcing, CQRS up front** — all explicitly rejected (P7 / constraint 8) as solving problems we don't have at the cost of solo-dev velocity and operational simplicity. Rejected until a metric demands them, and even then only the specific step needed.
- **Implications:** most realistic KarSetu growth is absorbed by Steps 1–3 with little or no code change; partitioning (Step 5) is natural because data is already keyed by `org`/`gstin`/`period`; a service extraction (Step 7) remains possible precisely because §5's boundaries and published interfaces are enforced now — but it is a documented last resort, not a plan.

### 39.2 What must NOT change while scaling

- **What:** scaling **preserves the invariants**: tenant isolation via app-scoping + RLS (§7) must hold across replicas and pools (each connection sets its org-scope GUC); integer-paise money (P5), deterministic/explainable engines (§15), versioned rulesets and reproducibility (P6), and auditability (§27) are unaffected by any scaling step.
- **Why:** performance work is the classic place invariants get quietly broken (a read replica that skips RLS setup; a cache that crosses tenants). Naming them as non-negotiable during scaling prevents that.
- **Rejected:** a "fast path" that bypasses RLS or scoping for throughput (defeats the isolation backstop — already rejected in §7.3); trading determinism for speed (never — P1).
- **Implications:** read replicas and pooled connections must still set the org-scope session variable (§7.2) before queries; any partitioning keeps `org_id` in the key; determinism tests (§34.2) remain release-blocking regardless of topology.

### 39.3 Deciding when to climb

- **What:** climb a step only on **observed metrics** (§29.1) — sustained API latency, job queue depth/lag, DB CPU/IO saturation, reconciliation run duration — not on speculation.
- **Why:** premature scaling steals time from PMF (P7) and adds operational surface a solo dev can't afford; metrics turn scaling into an evidence-based decision.
- **Rejected:** scaling on intuition or "just in case" (the over-engineering the constraints forbid).
- **Implications:** the modest metric set from §29.1 is exactly what triggers these decisions; each step is reversible/incremental, so the risk of climbing is low and the cost of waiting is just a threshold alert.

---

# 40. AI/ML boundaries

This section is the **hard fence** that operationalizes the product's most important constraints (1–4) and principle P2. It governs where intelligence may and may not act. Everything here is a **do-not-cross line for Codex** (echoed in §F).

### 40.1 Three tiers, with authority decreasing outward

- **What:** intelligence is organized in three concentric tiers, and **authority lives only at the centre**:

```
        ┌─────────────────────────────────────────────────────────────┐
        │  TIER 1 — DETERMINISTIC CORE  (authoritative)                 │
        │  normalization · reconciliation ladder · ITC status ·         │
        │  exposure · urgency · rules-based supplier reliability        │
        │  → pure, versioned, explainable, reproducible (§14–§20)       │
        │  → THE ONLY tier that decides money, matches, status,         │
        │    eligibility flags, or urgency                              │
        ├─────────────────────────────────────────────────────────────┤
        │  TIER 2 — NARROW ML  (advisory, later, earned)                │
        │  optional augmentation of supplier reliability ONCE           │
        │  sufficient history exists (§20.2)                            │
        │  → advisory only; explainable (feature contributions);         │
        │    never feeds reconciliation or ITC math; stat model is       │
        │    the floor + fallback                                        │
        ├─────────────────────────────────────────────────────────────┤
        │  TIER 3 — LLM ASSISTANT  (assistive only)                     │
        │  explain · draft · navigate · summarize                       │
        │  → operates on structured outputs of Tier 1; never computes   │
        │    or decides anything authoritative                          │
        └─────────────────────────────────────────────────────────────┘
```

- **Why:** this is the architectural expression of "deterministic core, assistive intelligence at the edges" (P2). It guarantees that anything a user acts on financially traces to a deterministic, versioned, explainable computation — while still capturing the real, safe productivity wins of ML (better prioritization when data supports it) and LLMs (explanation and drafting).
- **Rejected:** an "AI-first"/agentic architecture where a model orchestrates decisions (untestable, unexplainable, legally dangerous — already rejected in P2); a single blended AI risk score (violates the four-separate-layers rule — §17–§20); ML in the reconciliation/tax path (non-deterministic, forbidden — §15.1).
- **Implications:** the `ai` module depends only on **read models** exposed by other modules (§5.2) and can be deleted entirely without affecting a single computed number; Tier 2 is gated on data sufficiency (§20.2) and remains advisory; Tier 3 is stateless with respect to authority.

### 40.2 The LLM's explicit MUST-NOT list

- **What:** the LLM (Tier 3) **MUST NOT**: calculate or adjust ITC or any monetary figure; determine or alter a reconciliation match/outcome; **determine GST/tax eligibility** or make any authoritative tax decision; invent, infer, or "interpret" GST rules; move, hold, or schedule money; override, re-rank, or contradict a deterministic result; or write to any authoritative table. It **MAY**: explain an existing deterministic result by paraphrasing its **structured reason payload** (§16.3); draft human-facing text (e.g. a supplier follow-up) from structured action data (§21.3); help users navigate/summarize; answer product/how-to questions.
- **Why:** constraint 1 is absolute — an LLM making an authoritative tax decision is both a correctness and a liability failure for a compliance product. Restricting the LLM to *rendering* what the deterministic core already computed keeps its output consistent, testable, and safe, while still delivering genuine assistance.
- **Rejected:** letting the LLM compute or decide "just for suggestions" (users act on suggestions; a wrong-but-confident number is the worst outcome — P1); generating explanations by reasoning from raw data rather than the stored reason payload (fabrication risk — rejected in §16.3).
- **Implications:** the explainer is a **renderer of Tier-1 facts**, never a source of them; drafted text is always user-editable before use (§21.3); prompts are constructed from structured, minimal context (§40.3); the MUST-NOT list is enforced by the module boundary (the `ai` module has no write access to authoritative tables) and is a frozen decision (§F).

### 40.3 Grounding, data protection, and honesty

- **What:** LLM interactions are **grounded** in the tenant's already-computed, minimally-scoped data (data minimization, §31.2) and must **defer to "insufficient data"/"verify with a professional"** rather than guess (constraint 5, P8); **tenant data is never used to train external models** (§31.4); AI context is tenant-scoped (§7) and AI usage is logged for audit (§27) without leaking sensitive values into telemetry (§29.2). The assistant surfaces uncertainty and points to the deterministic source rather than manufacturing confidence.
- **Why:** grounding + deference are what keep the assistant honest and aligned with the product's verify-don't-assert stance; the no-training and scoping rules protect the sensitive financial data that is the whole trust proposition (§31).
- **Rejected:** free-form LLM answers ungrounded in computed data (hallucination — unacceptable in compliance); sending whole datasets to the model (privacy and minimization violation — §31.2); training on client data (a trust breach — explicitly disallowed, §31.4).
- **Implications:** a provider abstraction lets the LLM backend be swapped and keeps prompts/outputs auditable; every AI response can be traced to the deterministic facts it was grounded in; if the model is unavailable, the product **degrades gracefully** — deterministic results, statuses, exposure, and actions remain fully functional without any AI (the core never depends on Tier 2/3).

### 40.4 The ML boundary restated (Tier 2)

- **What:** ML may augment **only** supplier reliability (§20), **only** when sufficient per-supplier history exists, **only** as an explainable advisory signal, and **never** as an input to reconciliation or ITC computation; the transparent statistical model is always the floor and the fallback, and `Insufficient-data` remains a valid label.
- **Why:** constraint 3 — intelligence is *earned* by data and stays at the advisory edge; this prevents both premature ML (no data, no explainability) and contamination of the deterministic core.
- **Rejected:** ML reliability in V1 or ML anywhere in the money/matching path (rejected in §20.1/§20.2); auto-switching to ML without a data-sufficiency gate (overfitting, false confidence).
- **Implications:** the reliability layer records whether a label came from statistics or (later) an ML model and its version; ML can be turned off to fall back to pure statistics at any time; reliability influences prioritization/advice only (e.g. Payment Timing Advisory, §20.3), never the reconciliation outcome or ITC math.

---
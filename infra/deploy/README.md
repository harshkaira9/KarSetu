# infra/deploy — Deployment notes (P0)

KarSetu ships as a **modular monolith** built into a **single image** that runs as **two
deployables** from the same codebase:

- **api** — serves the versioned REST API (`uvicorn app.main:app`).
- **worker** — background processing. In P0 this is a placeholder (`app.worker_stub`); the
  job/queue framework is introduced in a later phase.

## Environments

| Environment | Object storage            | Notes                                          |
|-------------|---------------------------|------------------------------------------------|
| local/test  | MinIO (via Docker Compose)| Dev/test only. Never used in production.       |
| staging     | Managed S3-compatible     | India region.                                  |
| production  | Managed S3-compatible     | India region (product/security/trust policy).  |

Production data is hosted in an **India region** as a product/security and customer-trust
decision. This is **not** asserted here as a blanket DPDP data-residency requirement; applicable
cross-border transfer and localization obligations must be verified with legal counsel as the
relevant DPDP provisions come into force.

## Configuration

All configuration is supplied via environment variables (see `.env.example`). The application
**fails fast** at startup if required configuration is missing or invalid. Secrets are injected
by the platform (environment/secret manager) and are never committed to the repository.

## Database migrations

Migrations are applied explicitly with Alembic (`alembic upgrade head`) as a deploy step. The
application never auto-creates schema.

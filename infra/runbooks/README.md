# infra/runbooks — Operational runbooks (P0)

Runbooks grow with each phase. For P0 the operational surface is intentionally small.

## Bring up the local stack

```bash
cp .env.example .env
docker compose up --build
docker compose exec api alembic upgrade head
```

## Health checks

- Liveness:  `GET /v1/health` — process is up.
- Readiness: `GET /v1/ready`  — PostgreSQL and Redis reachable.

## Reset local data

```bash
docker compose down -v      # removes postgres + minio volumes
docker compose up --build
docker compose exec api alembic upgrade head
```

## Verify tenant isolation (RLS)

```bash
docker compose exec api pytest -m guardrail tests/guardrails/test_tenant_isolation.py
```

## Rotate the session secret

Update `SECRET_KEY` in the environment and restart the `api` service. Existing server-side
sessions remain valid (they are stored server-side); only signed artifacts are affected.

# Database migrations (Alembic)

Schema is managed exclusively through Alembic migrations. **We never call
`Base.metadata.create_all()` at runtime**, and migrations are **forward-only**: an applied
migration is never edited — you always add a new revision to move the schema forward.

## Conventions

- Money columns are stored as `BIGINT` integer paise (see `app.platform.db.types.MoneyType`);
  floating point is never used for money.
- Tenant-scoped tables carry an indexed `org_id` and get a Row-Level Security policy in the
  migration that introduces them.
- Constraint/index names follow the naming convention in `app.platform.db.base` so history
  stays readable and diffs are stable.
- The database URL is read from application settings at run time (`migrations/env.py`); no
  connection string is committed.

## Running

From the `backend/` directory, with the stack up (`docker compose up -d postgres`) and env
loaded from `.env`:

```bash
alembic upgrade head          # apply all migrations
alembic current               # show the applied revision
alembic history                # list revisions
alembic revision -m "message"  # create a new (hand-authored) revision
alembic upgrade head --sql     # render SQL without applying (offline)
```

## Revisions

- `0001_baseline` — creates the append-only `audit_logs` table and the trigger that rejects
  `UPDATE`/`DELETE` on it (tamper-evident audit trail).

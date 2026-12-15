# Database and migrations

PostgreSQL 16, SQLAlchemy 2.0 (async), Alembic.

## Current schema

```
users 1──* auth_sessions 1──* refresh_tokens
users 1──* one_time_tokens      (verify_email | reset_password)
users 1──* audit_logs           (actor; null for system events)
users 1──* financial_records    (income | expense | commitment)
users 1──* balance_snapshots    (user-reported, not a KobIQ balance)
users 1──1 financial_preferences
users 1──* savings_plans 1──* savings_contributions   (no balance column; totals are summed)
users 1──* opportunities 1──* opportunity_reports
users 1──* external_identities
users 1──* payment_orders 1──* payment_events
durable_jobs (PostgreSQL-backed leases and retries)
```

- Deleting a user cascades to sessions and tokens, but is blocked while audit entries name them.
  Accounts are suspended rather than deleted.
- `audit_logs` rejects UPDATE, DELETE and TRUNCATE by trigger.
- Revisions: `0001` empty baseline, `0002` accounts and audit,
  `0003` financial profile, `0004` savings, `0005` opportunities,
  `0006` external identities, payments and durable jobs. Money is `numeric(11,2)`.
- Migration `0006` creates external identities, payment orders/events and durable jobs.
- The configured database and a dedicated `kobiq_test` database can both be migrated with Alembic.
- `savings_contributions`: a confirmed row needs a payment reference, payment references are
  unique, and `(user_id, idempotency_key)` is unique.
- `opportunities`: a published `verified_vendor` must be verified, and verification needs a note.
  `opportunity_reports` allows one open report per user per listing.

## Commands

```bash
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "add users"   # then review the file by hand
uv run alembic check                                    # models and migrations agree?
uv run alembic downgrade -1
```

## Rules

- Import each new model module in `app/infrastructure/database/models.py`.
- Every migration has a working `downgrade`.
- Constraint names follow the naming convention in `base.py`.
- Timestamps are `timestamptz`, stored in UTC.
- Money will never be a floating-point column.
- Never edit a migration that has run outside your machine; add a new one.

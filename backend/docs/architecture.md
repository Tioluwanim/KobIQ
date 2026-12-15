# Architecture

A modular monolith: one deployable, organised by business domain.

```
app/
  main.py          application factory and lifespan
  core/            config, logging, errors, middleware
  api/             HTTP layer: health, shared dependencies, versioned router
  infrastructure/  database and Redis clients
  modules/         one package per domain (added from Phase 2)
  shared/          cross-domain value types (added when first needed)
```

Each module will hold `routes`, `schemas`, `service`, `domain` and `models`.

Dependency rules:
- `domain` imports no FastAPI, SQLAlchemy or provider code.
- Routes call services; services own database transactions.
- Modules call each other through services, never each other's tables.
- Only the Novac adapter knows Novac's field names.

Empty placeholder packages are not created ahead of their phase.

## Decisions

| Decision | Reason |
|---|---|
| App factory, resources on `app.state` | Tests build isolated apps; no import-time connections |
| Lazy connections | The app boots during a dependency outage; readiness reports it |
| Readiness checks the migration revision | Stops traffic reaching code that is ahead of the schema |
| Standard-library JSON logging | No extra dependency |
| Uvicorn access log off | It records query strings, which may carry one-time tokens |
| Validation errors omit input | Request bodies will contain passwords |
| PostgreSQL durable jobs | Financial reconciliation survives API restarts |
| `uv.lock` committed | Reproducible builds |

A rollback to older code will report `not_ready` once the schema has moved ahead. Use
forward fixes, or downgrade the schema deliberately.

## Roadmap

| Phase | Scope | Status |
|---|---|---|
| 1 | Setup, config, database, migrations, health | Done |
| 2 | Auth, users, roles, audit log, rate limiting | Done |
| 3 | Financial profile, money type, calculation engine | Done |
| 4 | Savings goals, plans and contribution history | Done |
| 5 | Opportunities and moderation | Done |
| 6 | Payment state machine, ledger, idempotency | Implemented foundation |
| 7 | Novac hosted checkout and verification | Implemented; live transaction not tested |
| 8 | Webhooks, reconciliation and durable jobs | Implemented foundation; bills/refunds remain limited |
| 9 | Investment scaffolding, disabled | |
| 10 | Security review, edge-case tests, final docs | |

## Phase 2 choices

| Decision | Reason |
|---|---|
| Sign-up is ordinary fintech registration | No OAU email required |
| Opaque refresh tokens, short JWT access tokens | Revocation is immediate and simple |
| Permissions checked, not role names | Roles can change without touching routes |
| SMTP through the standard library | Works with any provider |
| Phone number not unique | It is unverified, so it must not identify or block anyone |

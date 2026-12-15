# KobIQ backend

Student financial intelligence and opportunity platform, initially for OAU students.
KobIQ is not a bank and does not hold customer deposits. Novac is the payment provider.

**Status: core implementation with payment foundation.** Accounts, Firebase exchange, roles,
audit log, financial profile, intelligence calculations, savings plans, moderated opportunities,
payment persistence, Novac hosted checkout verification, webhooks, reconciliation jobs and activity
are implemented. Airtime, data and electricity fulfilment remain disabled until provider catalogue,
settlement and balance arrangements are confirmed.

## Run with Docker

```bash
docker compose up --build
curl http://localhost:8000/health/ready
```

## Worker

Run payment reconciliation separately from the API:

```bash
uv run python -m scripts.payment_worker
```

## Run without Docker

Needs Python 3.12+, [uv](https://docs.astral.sh/uv/), PostgreSQL 16 and Redis 7.

```bash
uv sync
cp .env.example .env            # then edit
uv run alembic upgrade head
uv run uvicorn app.main:create_app --factory --reload --no-access-log
```

OpenAPI docs: <http://localhost:8000/docs> (disabled in production). Locally, emails are
printed in the server terminal.

## Endpoints

Accounts and admin endpoints are in [docs/api.md](docs/api.md).

| Method | Path | Meaning |
|---|---|---|
| GET | `/health/live` | The process is up. Checks no dependencies. |
| GET | `/health/ready` | Database, migration revision and Redis. 503 if any fails. |

## Tests and checks

Tests need a real PostgreSQL database whose name ends in `_test`, and Redis. They downgrade
and upgrade that database, so never point them at data you want to keep.

```bash
uv run pytest                        # everything
uv run pytest -m "not integration"   # no PostgreSQL or Redis needed
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

## Environment variables

| Name | Required | Default | Notes |
|---|---|---|---|
| `DATABASE_URL` | yes | | Must use `postgresql+asyncpg://` |
| `REDIS_URL` | yes | | |
| `ENVIRONMENT` | yes | | `local`, `test`, `staging`, `production` |
| `JWT_SECRET` | yes | | 32+ random characters; example value rejected in staging and production |
| `ACCESS_TOKEN_TTL_MINUTES` | no | `15` | |
| `REFRESH_TOKEN_TTL_DAYS` | no | `30` | Longest a login lasts |
| `EMAIL_BACKEND` | no | `console` | Must be `smtp` in staging and production |
| `EMAIL_FROM`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` | for SMTP | port `587` | STARTTLS |
| `FRONTEND_BASE_URL` | no | `http://localhost:3000` | https in staging and production |
| `FORWARDED_ALLOW_IPS` | behind a proxy | `127.0.0.1` | Read by Uvicorn; see security notes |
| `DEBUG` | no | `false` | Rejected in staging and production |
| `LOG_LEVEL` | no | `INFO` | |
| `DOCS_ENABLED` | no | `true` | Must be `false` in production |
| `CORS_ALLOWED_ORIGINS` | no | empty | Comma-separated; `*` rejected; https outside local/test |
| `DATABASE_POOL_SIZE` | no | `5` | Per process |
| `DATABASE_MAX_OVERFLOW` | no | `5` | |
| `DATABASE_POOL_TIMEOUT_SECONDS` | no | `10` | |
| `HEALTH_CHECK_TIMEOUT_SECONDS` | no | `2` | |

## Deployment (baseline)

1. Inject secrets through the platform's secret manager, not a committed file.
2. Run `alembic upgrade head` once per release, before starting new instances.
3. Start the image; route traffic only when `/health/ready` returns 200.
4. Terminate TLS in front of the app.

Read [Before real users](docs/security.md#before-real-users) first.

## More

- [Architecture and roadmap](docs/architecture.md)
- [API](docs/api.md)
- [Financial calculations](docs/financial-engine.md)
- [Savings goals and contributions](docs/savings.md)
- [Opportunities and moderation](docs/opportunities.md)
- [Security design](docs/security.md)
- [Database and migrations](docs/database.md)
- [Error conventions](docs/errors.md)
- [Novac integration notes](docs/novac.md)

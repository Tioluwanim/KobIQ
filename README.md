# KobIQ

KobIQ is a student-focused financial services and opportunity platform initially targeting OAU students. It provides secure accounts, user-owned financial records, deterministic financial calculations, savings planning, moderated opportunities, and a foundation for payments through Novac.

KobIQ is not a bank and does not hold customer deposits or operate a customer wallet.

## Architecture

The backend is a modular FastAPI monolith under `backend/app/`:

- `core/` provides configuration, security, middleware, logging and shared exceptions.
- `api/v1/` registers versioned API routers.
- `infrastructure/database/` owns SQLAlchemy and Alembic integration.
- `modules/` contains domain modules with models, schemas, services and routes.
- `modules/intelligence/` is the dedicated boundary for future AI agents, Twin modelling, Guardian, simulation and intelligence orchestration.
- `modules/financial_profiles/` remains the source of truth for user-reported finance data.

The current intelligence module preserves the existing deterministic financial summary, upcoming commitment and affordability calculations. No predictive, AI Coach or Twin functionality is implemented.

## Technology

- Python 3.12+ and FastAPI
- Pydantic v2
- PostgreSQL 16 and SQLAlchemy 2 async
- Redis 7
- Alembic
- Argon2, PyJWT and Firebase Admin
- httpx and Novac hosted checkout
- pytest, Ruff and Mypy
- Docker and Docker Compose

## Project structure

```text
backend/
  app/
    api/v1/                 # versioned routes
    core/                   # settings, security, middleware
    infrastructure/         # PostgreSQL, Redis and model registry
    modules/
      auth/                 # email/password and Firebase sessions
      users/                # profiles and role management
      audit/                # append-only administrative audit records
      financial_profiles/   # user-entered financial records
      intelligence/         # deterministic finance engine and future intelligence boundary
      savings/              # planning and contribution history
      opportunities/        # listings, reports and moderation
      payments/             # payment ledger, Novac, webhooks and reconciliation
      notifications/        # email notification infrastructure
      activity/             # unified user activity feed
  alembic/                  # migration history
  docs/                     # detailed technical documentation
  tests/                    # unit and integration tests
  scripts/                  # operational scripts and payment worker
```

## Implementation status

| Area | Status |
|---|---|
| Email/password auth, sessions, reset and verification | Implemented |
| Firebase ID-token exchange | Implemented with Firebase credentials required for runtime verification |
| Users, roles and suspension | Implemented |
| Financial profiles and Decimal calculations | Implemented |
| Savings plans and reported contributions | Implemented; no KobIQ custody |
| Opportunities and moderation | Implemented |
| Payment order ledger and idempotency | Implemented |
| Novac hosted checkout initiation | Implemented adapter; test-mode HTTP initiation/verification passed |
| Server-side Novac verification | Implemented adapter and matching checks |
| Webhooks | Implemented IP-filtered receiver with provider re-verification |
| Durable reconciliation jobs | Implemented PostgreSQL job storage and worker |
| Activity feed | Implemented |
| Notifications | Existing email infrastructure preserved |
| Airtime, data and electricity | Disabled until bill contracts and operational funding are confirmed |
| Refund completion, payouts and virtual accounts | Disabled or foundation-only |
| AI/Twin/Guardian/simulation features | Deterministic Twin/Guardian/simulation implemented; Copilot and hosted model adapters are optional |
| Groq Copilot and conversation persistence | Implemented with safe fallback; live provider calls require `GROQ_API_KEY` |
| Hugging Face inference adapters | Implemented with configurable model IDs; live calls require `HF_TOKEN` |
| Mono webhook and pagination | Implemented; live merchant credentials/configuration required |
| Novac virtual account endpoints | Implemented; merchant permissions and live settlement require verification |

## Setup

Prerequisites:

- Python 3.12+
- PostgreSQL 16
- Redis 7
- Docker, optionally
- Novac test credentials only when payment testing is performed

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e .
pip install pytest pytest-asyncio httpx ruff mypy coverage pytest-cov
cp .env.example .env
```

For Docker:

```bash
cd backend
docker compose up --build
```

Copy [backend/.env.example](backend/.env.example) and replace placeholders. Never commit `.env` or real credentials.

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `ENVIRONMENT` | Yes | `local`, `test`, `staging` or `production` |
| `DATABASE_URL` | Yes | Async PostgreSQL URL; must start with `postgresql+asyncpg://` |
| `REDIS_URL` | Yes | Redis connection URL |
| `JWT_SECRET` | Yes | Secret for signed access tokens; at least 32 characters |
| `ACCESS_TOKEN_TTL_MINUTES` | No | Access-token lifetime, 1-60 minutes |
| `REFRESH_TOKEN_TTL_DAYS` | No | Refresh-session lifetime, 1-90 days |
| `EMAIL_BACKEND` | No | `console` or `smtp` |
| `EMAIL_FROM` | SMTP only | Sender address |
| `SMTP_HOST` | SMTP only | SMTP server |
| `SMTP_PORT` | No | SMTP port, default `587` |
| `SMTP_USERNAME` | SMTP only | SMTP account |
| `SMTP_PASSWORD` | SMTP only | SMTP secret |
| `FRONTEND_BASE_URL` | No | Verification/reset and payment redirect frontend origin |
| `CORS_ALLOWED_ORIGINS` | No | Comma-separated explicit origins |
| `FORWARDED_ALLOW_IPS` | No | Direct proxy addresses allowed to supply forwarded client IPs |
| `FIREBASE_PROJECT_ID` | Firebase only | Firebase project identity |
| `FIREBASE_CREDENTIALS_FILE` | Firebase only | Optional absolute credentials-file path |
| `NOVAC_PUBLIC_KEY` | Novac only | Hosted checkout public key |
| `NOVAC_SECRET_KEY` | Novac only | Backend-only verification and refund key |
| `NOVAC_BASE_URL` | No | Novac API base, default `https://api.novacpayment.com` |
| `NOVAC_ENVIRONMENT` | No | `test` or `live` |
| `NOVAC_WEBHOOK_ALLOWED_IPS` | No | Novac source IP allowlist |
| `NOVAC_TIMEOUT_SECONDS` | No | Provider HTTP timeout |
| `LOG_LEVEL` | No | Application log level |
| `DOCS_ENABLED` | No | OpenAPI UI toggle; must be false in production |
| `DEBUG` | No | Debug mode; must be false outside local/test |

## Database and migrations

Create PostgreSQL and Redis, configure the URLs, then:

```bash
cd backend
alembic upgrade head
alembic current
alembic heads
```

Generate a migration only after changing SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe change"
```

Review generated migrations before applying them. Downgrade one revision with:

```bash
alembic downgrade -1
```

Do not edit migrations that may already have been applied. Production migrations run before starting new API instances.

## Running

API:

```bash
cd backend
alembic upgrade head
uvicorn app.main:create_app --factory --reload --no-access-log
```

Payment reconciliation worker:

```bash
cd backend
python -m scripts.payment_worker
```

Docker:

```bash
cd backend
docker compose up --build
```

Health endpoints:

- `GET /health/live`
- `GET /health/ready`

## API

Base URL: `/api/v1`

OpenAPI: `http://localhost:8000/docs` in enabled environments. Production disables documentation and Swagger.

Major route groups: auth, users, admin, finance, intelligence, savings, opportunities, payments, webhooks and activity. Detailed contracts are in [backend/docs/api.md](backend/docs/api.md).

## Novac

Hosted checkout creates a persisted `PaymentOrder` before provider initiation. Initiation does not confirm collection. The backend verifies the original reference with the secret key and compares provider reference, NGN amount and currency before recording success.

Webhooks are not independently trusted: the IP is filtered, the event is deduplicated, and the server calls provider verification. Redirect returns and webhooks never deliver services alone.

Bills support is disabled until Novac bill catalogue schemas, purchase verification, operational balance, settlement and prefunding are confirmed.

## Testing

```bash
cd backend
pytest
pytest -m "not integration"
pytest tests/unit/test_engine.py
pytest tests/unit/test_payments.py
pytest tests/unit/test_firebase.py
ruff check app scripts alembic tests
ruff format --check app scripts alembic tests
mypy
pytest -m "not integration" --cov=app --cov-report=term-missing
pytest -m "not integration" --cov=app --cov-report=html
```

The integration suite requires a real PostgreSQL `_test` database and Redis. See [backend/tests/TEST_REPORT.md](backend/tests/TEST_REPORT.md).

## Security

- Passwords use Argon2; access and refresh tokens are separate.
- Refresh reuse revokes the affected session.
- Firebase trusts only server verification results, requires a verified email and refuses silent email takeover.
- Financial and payment operations are user-owned and state-controlled.
- Idempotency keys are database-constrained together with the user.
- Provider secrets are not returned by API schemas or ordinary logs.
- Webhooks validate a configured proxy/source boundary and reverify through the provider API.
- `NOVAC_SECRET_KEY` must remain server-only.

## Deployment

1. Inject secrets through a secret manager.
2. Set staging/production-safe settings and HTTPS origins.
3. Run `alembic upgrade head` before starting new API instances.
4. Start PostgreSQL, Redis and the API.
5. Start at least one payment worker instance.
6. Route traffic only after `/health/ready` succeeds.
7. Configure the Novac webhook URL and allowed source IPs.

## Known limitations

- Live Novac checkout and refund calls were not made.
- Bill purchase catalogue and fulfilment endpoints are not enabled.
- Settlement and operational-balance funding are unconfirmed.
- The migration must be applied against a real PostgreSQL test database.
- Integration tests were not executable in the current environment because the test database/Redis services were unavailable.
- No Twin, AI Coach, Guardian or predictive intelligence implementation exists.

## Development guidelines

- Keep intelligence logic under `app/modules/intelligence/`.
- Keep financial profiles authoritative for user-entered finance records.
- Use Decimal/Numeric for money and report missing values as unknown, not zero.
- Do not accept authoritative prices or success states from frontend input.
- Never mark success from a redirect or webhook alone.
- Add migrations for every persistent model change and register models for Alembic.
- Add focused unit tests, integration tests and owner/security assertions for financial changes.
- Keep provider-specific code inside the payment provider adapter.

## Documentation

Detailed documentation begins at [backend/docs/README.md](backend/docs/README.md).

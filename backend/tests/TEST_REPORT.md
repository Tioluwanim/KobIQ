# KobIQ Backend Test Report

**Project:** KobIQ Backend

**Report date:** 2026-12-14

**Backend version / commit:** Not available in a Git worktree in the current workspace.

**Environment:** Windows; Python 3.14.6; `.venv` virtual environment; remote PostgreSQL with dedicated `kobiq_test` database; remote Redis reachable; Docker integration services unavailable.

## 1. Test Execution Summary

| Test category | Result | Passed | Failed | Skipped |
|---|---|---:|---:|---:|
| Authentication | Not executed/integration blocked | 0 | 0 | 0 |
| User management | Not executed/integration blocked | 0 | 0 | 0 |
| Financial profiles | Unit engine covered; integration blocked | 15 engine tests passed as part of 64 unit tests | 0 | 124 integration tests deselected by unit command |
| Savings | Unit covered; integration blocked | Savings unit tests included in 64 | 0 | 124 integration tests deselected |
| Opportunities | Integration blocked | 0 | 0 | 0 |
| Payments | Unit covered; integration blocked | 2 payment unit tests included in 64 | 0 | 0 |
| Novac integration mocks | Not implemented as a separate integration mock suite | 0 | 0 | 0 |
| Bill payments | Not implemented | 0 | 0 | 0 |
| Webhooks | Not executed; no mock suite | 0 | 0 | 0 |
| Reconciliation | Not executed; no worker integration suite | 0 | 0 | 0 |
| Activity | Not executed; integration blocked | 0 | 0 | 0 |
| Notifications | Existing unit coverage included; integration delivery not executed | 0 | 0 | 0 |
| Security | Unit/app tests passed; integration blocked | Included in 64 unit tests | 0 | 124 integration tests deselected |
| Intelligence module compatibility | Passed | 15 engine tests included in 63 | 0 | 0 |

## 2. Commands Executed

```powershell
# Unit and non-integration suite
& '.venv\Scripts\python.exe' -m pytest -m "not integration" -q

# Focused engine tests
& '.venv\Scripts\python.exe' -m pytest tests/unit/test_engine.py -q

# Focused Firebase and payment tests
& '.venv\Scripts\python.exe' -m pytest tests/unit/test_payments.py tests/unit/test_firebase.py tests/unit/test_engine.py -q

# Unit coverage
& '.venv\Scripts\python.exe' -m pytest -m "not integration" --cov=app --cov-report=term-missing -q

# Lint
& '.venv\Scripts\python.exe' -m ruff check app scripts alembic tests

# Strict type check
& '.venv\Scripts\python.exe' -m mypy

# Alembic head check
& '.venv\Scripts\python.exe' -m alembic heads

# Syntax check
& '.venv\Scripts\python.exe' -m compileall -q app scripts alembic

# Complete pytest suite
& '.venv\Scripts\python.exe' -m pytest -q

# Firebase credential probe
& '.venv\Scripts\python.exe' -m scripts.firebase_probe

# Remote infrastructure probe
& '.venv\Scripts\python.exe' -m scripts.environment_probe

# Novac test-mode initiation and verification
# Key values are loaded safely from .env by the probe wrapper
& '.venv\Scripts\python.exe' -m scripts.novac_probe start --email kobiq-test@example.com
```

## 3. Test Results

- Unit/non-integration suite: **64 passed**, 124 deselected, 1 warning.
- Dedicated auth integration test: **1 passed** against `kobiq_test`.
- Full suite: **64 passed, 6 failed, 118 errors**.
- The 118 errors occurred while integration fixtures attempted to start test services or connect to PostgreSQL/Redis.
- The 6 failures were database integration/health tests that also failed because required services or test setup were unavailable.
- Mypy: passed, 115 source files checked.
- Ruff: passed.
- Unit coverage: **59%** across 2,852 statements.
- Alembic: head is `0006` and is applied in both the configured database and `kobiq_test`.
- Migrated configured database: `0006`, 17 public tables confirmed.
- API smoke on 2026-12-14: `/health/live` returned `ok`; `/health/ready` returned ready for database, migrations and Redis; OpenAPI returned HTTP 200.
- Python compilation: passed.
- Docker integration tests: not run.
- Database migration execution: not completed against a live test database.

## 4. Failed and Skipped Tests

### Database integration failures

- `tests/integration/test_database.py::test_migrations_upgrade_downgrade_and_match_models`
- `tests/integration/test_database.py::test_uncommitted_work_is_rolled_back`
- `tests/integration/test_database.py::test_ready_when_database_migrated_and_redis_up`
- `tests/integration/test_database.py::test_not_ready_when_migrations_are_behind`
- `tests/integration/test_database.py::test_not_ready_when_a_dependency_is_down[overrides0-failed0]`
- `tests/integration/test_database.py::test_not_ready_when_a_dependency_is_down[overrides1-failed1]`

Reason: the integration fixture could not start its database subprocess or connect to the required PostgreSQL/Redis test services. The `test_uncommitted_work_is_rolled_back` failure explicitly reported a refused connection.

Classification: environment limitation, not an application-defect determination.

Required next step: start PostgreSQL and Redis test services, configure `_test` database URLs, run migrations, and rerun the integration suite.

### Integration collection/setup errors

All remaining integration modules reported setup errors because the integration fixture could not create or reach the test database and Redis environment.

Classification: environment limitation. Application behavior was not exercised for those tests in this run.

## 5. External Integration Testing

- **Mocked Novac tests:** There is no separate mocked Novac adapter suite in the current test suite.
- **Actual Novac test-environment requests:** Performed. A NGN 100 checkout initiated successfully with HTTP 200. A repeat initiation with the same reference returned HTTP 400 `Transaction record exist`. Secret-key verification returned HTTP 200 and a test-domain `successful` response. Public-key verification behavior was also observed as HTTP 200, although the app uses the secret key.
- **Actual end-to-end Novac transaction:** Not performed. No test-card payment was submitted, so this is not a successful end-to-end collection claim.
- **Production Novac transaction:** Not performed.
- **Firebase credential verification:** Performed. Firebase Admin initialized with the configured credential file. A deliberately invalid token was rejected with `InvalidIdTokenError`. A real browser-issued Firebase ID token was not exchanged.
- No live payment or Firebase behavior is claimed in this report.

## 6. Database Verification

- Migration files parse and compile.
- Alembic reports the current head as `0006`.
- Remote PostgreSQL login and Redis PING succeeded.
- A dedicated `kobiq_test` database was created and migrated to `0006`.
- The full migration downgrade/upgrade cycle remained slow on the remote Supabase pooler and did not complete within the bounded run.
- SQLAlchemy model registration includes payment and external identity models.
- Integration migration/model consistency test remains not executed.

## 7. Security Verification

Performed:

- Ruff checks passed.
- Mypy checks passed across 113 source files.
- Unit tests included existing access-control, logging redaction and financial calculation coverage.
- Source review confirmed payment states cannot transition directly to success except through verification logic.
- Source review confirmed provider references, NGN currency and saved amounts are compared before success.

Not performed:

- PostgreSQL concurrency/idempotency tests.
- Redis rate-limit integration tests.
- Real browser-issued Firebase ID-token exchange.
- Real Novac webhook delivery and source-IP validation.
- Penetration testing.

## 8. Final Test Status

**PARTIAL:** Unit tests, lint, Mypy, live provider probes, migration to `0006`, dedicated test-database creation, API health/OpenAPI smoke tests and one auth integration test pass. The full remote integration suite did not reach a complete summary within its bounded run, and no Firebase browser-ID exchange or completed Novac test-card transaction was performed.

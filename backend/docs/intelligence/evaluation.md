# Evaluation and Verification

## Unit evaluation implemented

- Canonical event validation: unknown amounts, required currency and timezone-aware timestamps.
- Profile normalization: recurring assertions are not turned into transaction rows; commitments
  have no implied cash direction.
- Forecast baselines: Decimal outputs, seasonal minimum history, rolling-origin MAE/WAPE/sMAPE/
  MASE and deterministic baseline choice.
- Guardian event scoring: insufficient and zero-variation baselines remain `UNKNOWN`; varied
  history produces a robust deviation score.
- Simulation date alias conversion and history safety.
- Opportunity ranking evidence and conservative `NEEDS_REVIEW`.
- Existing intelligence foundation tests.

These are deterministic unit tests; they are not evidence of live provider behavior or
production-risk accuracy. No labeled fraud dataset, opportunity-match labels or personal financial
time series are present, so precision/recall, interval calibration and model lift are **NOT
MEASURED**.

## Database and service validation

Alembic offline SQL rendering and model import/metadata checks can run without a database. Actual
PostgreSQL migration execution, async persistence, `SKIP LOCKED` worker retries, Redis, account
isolation integration tests and live Compose worker operation require services and must be
reported separately.

## Latest run

- `python -m pytest -q tests\unit`: **92 passed**, one Starlette/httpx deprecation warning.
- Full `python -m pytest -q`: **92 passed, 6 failed, 118 errors**. All six failures are
  database/readiness checks; integration setup errors include `ConnectionRefusedError (WinError
  1225)` because PostgreSQL/Redis are unavailable at their configured local ports. No passing
  database integration result is claimed.
- Focused Ruff on changed Intelligence/API/tests/worker: **passed**.
- Focused mypy: **one diagnostic in pre-existing `app/modules/payments/service.py:151`**;
  no diagnostics reported in changed Intelligence sources.
- `python -m compileall -q ...`: **passed**.
- `python -m alembic upgrade head --sql`: **passed** (offline SQL generation only).
- Intelligence model registry import: **passed**, six Intelligence tables registered.
- Local PostgreSQL `localhost:5432` and Redis `localhost:6379`: **BLOCKED/unavailable**;
  database migration execution and service integration tests were not run.

See [implementation-report.md](./implementation-report.md) for scope and known limitations.

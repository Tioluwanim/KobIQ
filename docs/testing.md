# Testing

## Actual local checks (this environment)
- Backend lint: `python -m ruff check app scripts alembic tests` (PASS)
- Backend targeted unit tests: payments/engine/intelligence/savings (PASS)
- Backend non-integration full run: partial/fail due missing `asyncpg` in local Python env for `tests/unit/test_app.py` setup
- Frontend checks: NOT RUN (node_modules/deps not installed)

## Recommended CI/runtime checks
- Backend: install dev deps incl. asyncpg; run `pytest -m "not integration"` and integration suite with DB/Redis.
- Frontend: `npm ci`, `npm run test`, `npm run build`, and Playwright smoke with backend running.
- Manual/provider QA: Novac sandbox checkout + webhook + verify; Mono sandbox connect/sync/disconnect (when enabled).

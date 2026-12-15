# KobIQ Test Report

Date: 2026-12-15 (local run)
Environment: Windows workspace, Python 3.14.3, Node v24.18.0/npm 12.0.2. Frontend dependencies not installed in this environment.

## Commands run (actual)

### Backend
- `cd backend; python -m ruff check app scripts alembic tests`
  - Result: PASS
- `cd backend; python -m pytest -q tests/unit/test_engine.py tests/unit/test_payments.py`
  - Result: PASS (19 passed)
- `cd backend; python -m pytest -q tests/unit/test_engine.py tests/unit/test_payments.py tests/unit/test_intelligence_foundation.py tests/unit/test_savings.py`
  - Result: PASS (30 passed, after aligning stale intelligence test to existing `provenance.evidence` API)
- `cd backend; python -m pytest -m "not integration" -q`
  - Result: PARTIAL/FAIL (56 passed, 2 failed, 11 errors, 124 deselected, 1 warning)
  - Cause observed: `ModuleNotFoundError: asyncpg` during `tests/unit/test_app.py` app DB setup in this env (not integration-marked but requires DB driver/runtime setup).

### Frontend
- `cd frontend; npx --no-install tsc --version`
  - Result: FAIL/NOT RUN (TypeScript not installed locally; `node_modules` missing)
- `cd frontend; npm run test`
  - Result: NOT RUN in this pass (dependencies not installed)

## Coverage / scope notes
- Ran targeted unit suites for deterministic engine, payments, intelligence foundation (existing API), and savings.
- Did NOT run integration tests (`-m integration` deselected / no DB/Redis/services configured).
- Did NOT run Playwright/E2E, real Novac checkout/webhook verification, or real Mono connect/sync/disconnect.
- Did NOT run frontend build/typecheck/tests because frontend deps are not installed.

## Honest status
- Backend static lint (touched scope): PASS
- Backend targeted unit tests: PASS
- Backend full non-integration suite in this env: PARTIAL/FAIL (env/driver issue: asyncpg)
- Frontend typecheck/tests/build: NOT RUN (missing local deps)
- Payment provider live flow (Novac): NOT RUN
- Bank provider live flow (Mono): NOT RUN

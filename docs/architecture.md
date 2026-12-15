# KobIQ Architecture (Current)

## Monorepo
- `frontend/`: Next.js app (landing + auth + onboarding + authenticated dashboard)
- `backend/`: FastAPI modular monolith (async SQLAlchemy + Postgres, Alembic migrations)
- `backend/app/modules/intelligence/`: existing deterministic intelligence foundation (Twin/Guardian/Simulation + provenance/source registry)

## Backend modules (relevant)
- `auth`: register/login/refresh/logout, email verification/reset, Google/Firebase token exchange endpoint
- `users`: profile/me
- `financial_profiles`: manual financial records, balance snapshots, preferences, summary/affordability
- `savings`: savings plans and contributions
- `opportunities`: opportunity listing/detail/submission/moderation
- `payments`: Novac-backed order/checkout/verify/webhook/reconciliation (server-side confirmation source of truth)
- `bank_connections` (added): optional Mono connection foundation (consent, link, accounts, transactions, sync, disconnect). Provider-isolated.
- `intelligence`: deterministic Twin/Guardian/Simulation APIs over existing finance/savings/payment data; provider-independent context.

## Frontend integration
- `frontend/src/lib/api.ts`: API client (Bearer token, refresh-on-401, backend error envelope parsing)
- `frontend/src/app/app/page.tsx`: authenticated dashboard (manual finance, plans, opportunities, activity, optional bank connect, affordability + simulation)
- `frontend/src/app/app/payments/complete/page.tsx`: server-side payment verification landing page

## Data flow (intended)
- Manual records/balance/preferences -> financial profile APIs -> deterministic finance engine + intelligence context
- Novac checkout/verify/webhook -> payment orders/events -> server-side status + reconciliation
- Mono (optional) -> bank connections/accounts/transactions (normalized) -> intelligence context summaries/provenance (no raw bank secrets to frontend)

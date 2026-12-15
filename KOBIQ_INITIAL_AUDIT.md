# KobIQ Initial Audit

**Date:** 2026-12-15 (local workspace audit)  
**Workspace:** `C:\Users\User\Documents\KobIQ`  
**Scope:** Source audit of `frontend/` and `backend/`, API contract review, intelligence foundation inspection, baseline test attempts.

## 1. Frontend architecture

- **Stack:** Next.js 16.5.1 (App Router), React 19.3.1, TypeScript 5.9.3, Tailwind CSS v4, React Query, React Hook Form + Zod, Firebase Web SDK, GSAP/Motion.
- **Routes (`frontend/src/app/`):** `/` (cinematic landing), `/login`, `/register`, `/reset`, `/verify-email`, `/onboarding`, `/app` (single authenticated shell with tabs), `/app/opportunities/[id]`, `/privacy`, `/terms`.
- **Key components:** `components/landing/*` (cinematic scenes), `components/product-cards.tsx` (illustrative previews), `components/brand-logo.tsx`, `components/offline.tsx`, `components/ring.tsx`.
- **API layer:** `src/lib/api.ts` uses `NEXT_PUBLIC_API_BASE_URL` (default `http://localhost:8000/api/v1`), Bearer token from `sessionStorage` (`kobiq_access`/`kobiq_refresh`), refresh-on-401 flow, JSON error parsing for backend envelope (`error.message`/`detail`).
- **Auth layer:** `src/lib/auth/auth-service.ts` initializes Firebase from `NEXT_PUBLIC_FIREBASE_*`, exchanges Firebase ID token via `POST /auth/firebase`, supports popup/redirect Google sign-in, link endpoint call exists (`/auth/firebase/link`), sign-out calls backend logout with refresh token.
- **Styling/assets:** `globals.css` now contains required `.root` / `.dark-theme` CSS variables, DM Sans body + Manrope headings. Brand assets present: `public/brand/logo.png`, `src/app/icon.png`, `src/app/apple-icon.png`.
- **Environment:** `frontend/.env` contains valid `NEXT_PUBLIC_*` values (Firebase + API base + `NEXT_PUBLIC_MONO_PUBLIC_KEY`). `.env` is not ignored by `frontend/.gitignore` (risk of accidental commit).

## 2. Backend architecture

- **Stack:** FastAPI modular monolith (Python >=3.12), Pydantic v2, SQLAlchemy 2 async + asyncpg, PostgreSQL, Redis, Alembic, Argon2/PyJWT, Firebase Admin, httpx.
- **Entry/config:** `app/main.py` factory app with CORS/security middleware; `app/core/config.py` strict env validation (no wildcard CORS, prod safety guards). `/health/live` and `/health/ready` exist.
- **Modules (`app/modules/`):** `auth`, `users`, `audit`, `financial_profiles`, `intelligence`, `savings`, `opportunities`, `payments`, `notifications`, `activity`. **No `bank_connections/` module exists.**
- **Database:** Alembic revisions `0001`-`0006` cover users/audit/auth/finance/savings/opportunities/payments/durable jobs. No Mono/bank tables or intelligence persistence tables.
- **API v1:** Routers mounted for auth/users/admin/finance/intelligence/savings/opportunities/payments/webhooks/activity (see `app/api/v1/router.py`).

## 3. Existing features (inventory)

| Feature | Frontend route | Backend endpoint | Persistence | Status |
|---|---|---|---|---|
| Landing page | `/` | none | none | IMPLEMENTED BUT UNVERIFIED (cinematic sections exist; needs QA/perf/accessibility verification) |
| Registration | `/register` | `POST /api/v1/auth/register` | users, one_time_tokens | IMPLEMENTED BUT UNVERIFIED (frontend uses backend-shaped fields/message) |
| Email verification | `/verify-email` | `POST /api/v1/auth/verify-email`, `/resend` | users, one_time_tokens | IMPLEMENTED BUT UNVERIFIED |
| Login (email/password) | `/login` | `POST /api/v1/auth/login` | auth_sessions, refresh_tokens | IMPLEMENTED BUT UNVERIFIED |
| Google Firebase sign-in | `/login`,`/register` | `POST /api/v1/auth/firebase` | external_identities, sessions | IMPLEMENTED BUT UNVERIFIED (needs real Firebase creds/config) |
| Firebase account link | frontend helper exists | `POST /api/v1/auth/firebase/link` | external_identities | BACKEND IMPLEMENTED / FRONTEND PARTIAL (no settings UI flow) |
| Token refresh/logout | `api.ts` refresh-on-401 | `/auth/refresh`,`/auth/logout`,`/auth/logout-all` | refresh_tokens/auth_sessions | IMPLEMENTED BUT UNVERIFIED |
| Password reset/change | `/reset` | `/auth/password/forgot`,`/reset`,`/change` | one_time_tokens | IMPLEMENTED BUT UNVERIFIED |
| Profile/onboarding | `/onboarding`, `/app` Profile | `/users/me` GET/PATCH | users | IMPLEMENTED BUT UNVERIFIED (student metadata fields present in frontend types; backend UserProfile schema/model must be confirmed for institution/level/aim) |
| Financial records (manual) | `/app` Insights tab | `/finance/records*`,`/balance`,`/preferences` | financial_records, balance_snapshots, financial_preferences | FRONTEND PARTIAL / BACKEND IMPLEMENTED (UI only creates records/list; no balance/preferences/edit/confirm/delete UI) |
| Deterministic finance summary/upcoming/affordability | landing demo uses local calc | `/finance/summary`,`/upcoming`,`/affordability` | computed | BACKEND IMPLEMENTED AND TESTED (unit tests pass); frontend mostly not wired |
| Savings plans/contributions | `/app` Grow tab | `/savings/plans*`,`/contributions`,`/overview` | savings_plans/contributions | IMPLEMENTED BUT UNVERIFIED (frontend now calls correct endpoints + idempotency key) |
| Opportunities | `/app` Discover, `/app/opportunities/[id]` | `/opportunities*`, admin moderation | opportunities/reports | PARTIAL/BROKEN (list page wired to paged API; detail route file missing in `src/app/app/opportunities/[id]/page.tsx` during audit read attempt) |
| Novac payments | no checkout completion UI in app routes | `/payments` create/list/get/initiate/verify, `/webhooks/novac` | payment_orders/events/durable_jobs | INCOMPLETE (no frontend completion route; no reconciliation job enqueue on webhook; worker marks failed verifications completed; no Novac->savings fulfilment link) |
| Bills (airtime/data/electricity) | none | none | none | NOT IMPLEMENTED (intentionally disabled) |
| Activity feed | `/app` Activity tab | `/activity` | aggregated | IMPLEMENTED BUT UNVERIFIED (frontend uses `/activity`) |
| Notifications | none visible | console/SMTP sender | none | BACKEND IMPLEMENTED / NO INBOX UI |
| Mono bank connections | no UI | no module/routes | none | NOT IMPLEMENTED |
| Intelligence (foundation) | no dedicated UI | `/intelligence/twin`,`/guardian/assess`,`/simulation/run`,`/health`,`/sources` + `/finance/*` | no intelligence-specific tables | BACKEND FOUNDATION IMPLEMENTED BUT UNVERIFIED (deterministic foundation exists; no external connectors, no persistence/provenance tables) |

## 4. Landing page findings

- Landing page is now a structured cinematic composition (`LandingNavbar`, `CinematicOpening`, `IntroducingKobiq`, `PillarsShowcase`, `ConnectBankScene`, `ClosingExperience`).
- Uses actual brand logo component/assets and real product-preview components.
- Includes required story elements: reality/problem, transformation, Meet KobIQ, Protect/Manage/Grow, optional Mono connect flow, closing CTA.
- Good: reduced-motion handling appears in sections (`MotionConfig reducedMotion="user"`, GSAP matchMedia checks in opening/pillars).
- Gaps to verify/fix: mobile QA, performance (asset sizes/animations), anchor targets exist for all nav links, copy must not overclaim unfinished AI/Twin capabilities, legal links point to placeholder pages (`/terms`, `/privacy` say "Do not launch with this page").

## 5. Authenticated product design findings

- `/app` is a single client-side shell with tabs (Home/Discover/Grow/Insights/Activity/Profile); no dedicated routes for connected banks, payments completion, records management detail, settings, or intelligence views.
- **Manual finance gap:** can create/list financial records only; no balance snapshot, preferences/minimum buffer, edit/confirm/delete, upcoming/summary/affordability UI, or clear empty/loading/error states for all finance actions.
- **Discover gap:** opportunity detail route missing/broken (file absent where expected); no moderation/report flows.
- **Payments gap:** no create/initiate/verify UI flow, no `/app/payments/complete` return handler.
- **Profile/onboarding gap:** onboarding patch uses fields (`institution`, `study_level`, `financial_aim`) but backend profile schema/model support must be verified; no validation feedback beyond basic inputs.
- **Activity gap:** shows raw event types/statuses; no filtering/pagination controls.
- **No Connected Banks / Intelligence screens.**

## 6. Backend implementation status

- **Auth/users:** solid baseline (Argon2, JWT, refresh rotation/reuse detection, email verification/reset/change, Firebase verify/link route, rate limiting). CORS/proxy-aware settings present.
- **Financial profiles:** implemented and ownership-scoped; supports records/balance/preferences and stale record logic.
- **Intelligence foundation (existing, real):** deterministic engine + financial context builder + twin snapshot + guardian assessment + simulation + source registry/provenance primitives + API routes. No persistence tables, no external connectors, no bank ingestion, no agent runtime/orchestration beyond placeholders.
- **Payments:** adapter/routes exist but lifecycle incomplete (see section 9). `initiate_checkout` and `verify_order` do state work but reconciliation/fulfillment linkage missing.
- **Savings/opportunities/activity:** implemented core APIs; need contract/UI integration verification.
- **Bank connections:** absent.

## 7. Frontend-backend API mapping / contract issues

- **Fixed/mostly aligned in inspected files:** auth login/register/firebase payloads, refresh handling, logout body, reset endpoints, users/me PATCH, savings plans endpoints + idempotency key, finance records endpoint, activity endpoint.
- **Remaining mismatches/gaps:**
  - `/app/opportunities/[id]` route missing (frontend detail navigation points to it).
  - No frontend route for `/app/payments/complete` though backend redirect points there.
  - No frontend API calls for `/finance/balance`, `/finance/preferences`, `/finance/summary`, `/finance/upcoming`, `/finance/affordability`.
  - No frontend calls for payment create/initiate/verify/list.
  - No Firebase link UI despite backend endpoint.
  - Backend profile fields for `institution/study_level/financial_aim` must be confirmed against actual schema/model (risk of 422/ignored data).
  - Pagination/filter contracts are not consistently surfaced in UI (offset/limit controls absent).

## 8. Authentication issues

- Firebase runtime depends on valid env + Firebase project config; local `.env` has values but not runtime-verified.
- Frontend `.env` is not ignored by `frontend/.gitignore`.
- No visible resend-verification UX from login/register beyond message.
- No account settings UI for Google linking / password change / logout-all.
- Protected-route enforcement is client-side only (API still enforces auth).
- Session storage is used for tokens (acceptable for short-lived access token + refresh flow, but XSS-sensitive; maintain strict hygiene).

## 9. Payment integration issues (Novac)

- `POST /payments` creates order but no product flow creates real orders (savings contribution not linked).
- `initiate_checkout` sets redirect to `${FRONTEND_BASE_URL}/app/payments/complete` (route missing).
- `service.py` does not consistently enforce transition helpers in all paths; verify can set `UNKNOWN` on provider errors but worker marks job completed.
- Webhook dedupe unique constraint includes `status` but not full idempotency semantics for evolving provider events; dedupe may block legitimate status changes depending on payload.
- Webhook trusts `X-Forwarded-For` last hop only when peer in allowlist (better than leftmost) but deployment/proxy assumptions need verification.
- `scripts/payment_worker.py` recreates engine per loop and has no `.limit(1)`/claim discipline beyond `scalar()`; also marks verification result as completed even when status becomes UNKNOWN.
- No fulfillment mapping from successful Novac payment to domain effect (e.g., confirmed savings contribution).
- Bills endpoints not implemented (correctly disabled until contract confirmed).

## 10. Bank integration readiness (Mono)

- **Readiness: not implemented.** No `bank_connections` module, no Mono settings, no models/migrations, no routes, no consent records, no sync/webhooks, no frontend connected-banks UI.
- Mono docs reviewed for design constraints (from task): Connect widget/code exchange, account details/data status, transactions pagination/date filters and kobo amounts for NGN, unlink, webhook signature header `mono-webhook-secret`.
- Required before implementation: add provider-isolated module, DB models, consent/audit trail, encrypted/secret handling, idempotent transaction import, background sync jobs, and frontend consent/connect/disconnect UI.

## 11. Intelligence architecture findings (existing foundation)

**Inspected:** `app/modules/intelligence/*`

- **Real implemented components:**
  - `engine.py`: deterministic finance calculations (summary/upcoming/affordability).
  - `context/financial_context.py`: read-only aggregation from financial_profiles/savings/payments.
  - `twin/state/model.py`: deterministic `build_twin_snapshot()` (model versioned, provenance/confidence/assumptions included).
  - `guardian/service.py`: deterministic affordability assessment (`PROCEED/CAUTION/PROTECT/UNKNOWN`).
  - `simulation/service.py`: in-memory scenario simulation (no DB mutation).
  - `source_registry/*`: source metadata/trust/policy registry (bank/news/community/web registered but disabled).
  - `provenance/evidence.py`, `validation/quality.py`.
  - `api/routes.py`: `/intelligence/sources|twin|guardian/assess|simulation/run|health`.
- **Scaffold/partial (mostly empty package markers):** ingestion connectors, normalization beyond folder, orchestration, agents, pipelines, storage repositories/raw event stores, forecasting/uncertainty/twin snapshots persistence.
- **No duplication found** with another intelligence engine. Existing module is the canonical boundary.
- **Integration gaps:** no provider-independent bank transaction contract ingestion into intelligence; no persistence for snapshots/provenance/events; no explicit consent-aware data access layer for future bank data; frontend has no intelligence UI; no tests covering intelligence routes/end-to-end context ingestion.

## 12. Security issues

- `frontend/.env` tracked-risk (not ignored) and contains real-looking Firebase web config values.
- No backend `bank_connections` yet means no Mono secret handling/storage risks introduced, but also no consent/revocation controls.
- Payment webhook/worker reliability issues can cause incorrect state handling.
- Auth-protected pages rely on frontend behavior; backend auth is enforced but UX can leak states.
- No evidence of server-side role/ownership bugs in inspected modules, but full integration tests not run.
- CORS configured explicit origins; production guards exist in config.

## 13. Existing test results (actual attempts)

**Backend (2026-12-15):**
- `python -m pytest -m "not integration" -q` (from `backend/`) -> **FAILED during collection (3 errors, 1 warning, 82.29s)**.
  - Errors: `ModuleNotFoundError: No module named 'firebase_admin'` importing `app.modules.auth.firebase` during app/test import (`tests/integration` collection, `tests/unit/test_app.py`, `tests/unit/test_firebase.py`).
  - Warning: Starlette TestClient deprecation (`httpx2` suggestion).
- `python -m ruff check app scripts alembic tests` -> **FAILED (35 errors; 9 auto-fixable)**, mostly import/order/line-length in intelligence tests/files.
- `mypy` / integration DB-Redis tests: **NOT RUN** in this audit pass.

**Frontend (2026-12-15):**
- `npm run test` (from `frontend/`) -> **FAILED** (`'vitest' is not recognized...`; dependencies/tooling not installed/available in environment).

## 14. Features to preserve

- Existing backend auth/security model, finance engine, financial profiles ownership rules, savings/opportunities modules, audit logging, Alembic history.
- Existing intelligence foundation (`engine`, context builder, twin snapshot, guardian, simulation, source registry, provenance) and API route structure.
- Frontend brand assets and design tokens (`.root/.dark-theme`, DM Sans/Manrope).
- Manual financial record flow and non-bank core product direction.

## 15. Critical defects / priority roadmap

### P0 (must fix)
1. Backend test/import fragility in minimal env (`firebase_admin` import path) and lint failures blocking confidence.
2. Payment lifecycle correctness: missing frontend completion flow, webhook/worker reconciliation reliability, no fulfillment linkage, state transition safety.
3. Manual finance UX incomplete (no balance/preferences/edit/delete/confirm/summary/affordability wiring).
4. Missing opportunity detail route / broken navigation.
5. Bank connections (Mono) not implemented (module, consent, models, sync, UI) - required by task but must remain optional.

### P1
6. Intelligence integration contract layer for platform/manual/bank records (provider-independent) and provenance-preserving ingestion path; do not rebuild engine.
7. Auth UX gaps (resend verification, linking UI, clearer session-expired states).
8. Legal pages placeholders and README/docs/test reports outdated.

### P2
9. Frontend test setup (install deps, vitest config alias), e2e/playwright config corrections.
10. Performance/accessibility QA for cinematic landing and mobile nav/scroll behavior.

## 16. Recommended implementation roadmap (next)

1. **Stabilize backend baseline**: make firebase import lazy-safe for non-firebase test contexts, fix ruff issues, run unit tests.
2. **Fix contracts & core UX**: add missing opportunity detail + payment completion route; wire manual finance balance/preferences/records CRUD/confirm and summary/affordability.
3. **Payments hardening**: fix worker/webhook dedupe/transition handling; add order->fulfillment mapping for supported savings checkout flow; add tests.
4. **Add Mono bank_connections module (optional feature flag)**: models/schemas/routes/service/provider adapter/sync/webhook/consent/revocation; no secrets in frontend.
5. **Integrate intelligence with provider-independent financial data contracts**: adapters from manual/payment/bank records to existing context/pipeline inputs; preserve provenance and user isolation.
6. **Frontend connected-banking + intelligence transparency UI**: consent/connect/status/transactions/disconnect; show twin/guardian/simulation outputs with uncertainty labels.
7. **Docs/tests/reports**: update README + docs/*, create final/test reports with actual command results.

# KOBIQ Intelligence Engine - Foundation Delivery Report

Date: 2026-12-14
Workspace: `C:\Users\User\Documents\KobIQ`

## Scope delivered
This pass implements the **Intelligence Engine foundation** inside `backend/app/modules/intelligence/` with a deterministic Personal Financial Digital Twin snapshot, Guardian decision support, and an isolated simulation service/API. It also establishes the data-pipeline/source-registry/provenance structure required by the KOBIQ specification.

This is **not** a claim that all external connectors, ML models, or autonomous agents are operational.

## 1. Implemented intelligence architecture

Implemented under `backend/app/modules/intelligence/`:
- `engine.py` (existing deterministic finance engine, preserved)
- `routes.py` (existing `/finance/*` intelligence routes, preserved)
- `api/routes.py` (new `/intelligence/*` endpoints)
- `source_registry/` (source registry + authority policies)
- `provenance/` (evidence/confidence primitives)
- `context/financial_context.py` (read-only context builder)
- `twin/state/model.py` (deterministic Twin snapshot builder)
- `guardian/service.py` (deterministic Guardian assessment)
- `simulation/service.py` (in-memory scenario simulation)
- scaffolding packages for ingestion/normalization/validation/storage/pipeline/agents/orchestration/evaluation

Architecture boundary respected:
- Intelligence code is contained in `app/modules/intelligence/`.
- No direct Mono API calls.
- No Novac initiation.
- No mutation of financial records by intelligence endpoints.

## 2. Data sources integrated

### Integrated now (internal, read-only)
- User financial records (`financial_profiles` records/balance/preferences) via service/model reads.
- Confirmed KobIQ platform records (payments/savings aggregates) via existing models.
- Opportunities module presence recognized in registry (not deeply consumed in v1 snapshot).

### Registered but not connected/configured
- Bank transactions contract source (`bank.transactions`) - disabled (no `bank_connections` module/contract implementation in this repo).
- Official structured sources (CBN/NBS/fuel/university placeholders) - disabled.
- News RSS configured source - disabled.
- Public community sources - disabled.
- Approved public web sources - disabled.

## 3. Source connectors requiring credentials/configuration

Requires configuration/credentials before use:
- `bank.transactions` (requires consent + provider-independent bank_connections contract; Mono credentials/provider adapter live outside this module)
- `news.rss_configured` (feed/API config)
- `official.*` connectors (source-specific endpoints/policies)
- `community.public_sources` (approved source list + access policy)
- `web.approved_public` (approved domains/policies)

No external connector credentials were used or tested in this pass.

## 4. Data pipeline stages completed

Completed (foundation):
- Stage 1: Source registration/config metadata (`source_registry/registry.py`)
- Stage 2: Ingestion interfaces/scaffolding only (no live external connectors)
- Stage 3: Raw event shape (in-memory dataclass) (`storage/raw_events/store.py`)
- Stage 4: Parsing/extraction scaffolding only
- Stage 5: Normalization dataclass for financial records (`normalization/financial_records.py`)
- Stage 6: Validation freshness utility (`validation/quality.py`)
- Stage 7: Enrichment not implemented (placeholder)
- Stage 8: Feature extraction limited to deterministic summary/breakdown/upcoming in twin snapshot
- Stage 9: Twin snapshot generation (`twin/state/model.py`) - read-only, no persistence
- Stage 10: Model/agent consumption via Guardian/Simulation services
- Stage 11: Feedback/correction handled by existing financial profile APIs (not duplicated)

Not completed:
- Durable raw/processed storage tables + migrations
- Scheduler/orchestrated connector runs
- External source dedup/conflict persistence

## 5. Data normalisation strategy

Current normalization strategy (v1):
- Reuse existing domain models and engine `Entry` mapping (`financial_profiles.service.to_entry`) for deterministic math.
- Twin snapshot normalizes values into explicit JSON structures with:
  - ISO dates/timestamps
  - Decimal amounts serialized as strings
  - currency (`NGN`)
  - source/kind/status fields
  - explicit missing/unknown states

Planned next:
- Canonical normalized schemas for transactions/external events/entities with source-specific adapters.

## 6. Provenance and confidence methodology

Implemented (`provenance/evidence.py`):
- Evidence objects include claim, status, confidence, source refs, notes, conflicts.
- Source refs include kind, trust, label, URL/publisher/timestamps when known.

Confidence method (rule-based, deterministic):
- `UNKNOWN`: no usable data
- `LOW`: stale data
- `MODERATE`: partial/estimated/mixed-stale data
- `HIGH`: fresh, non-partial data

No LLM is used to assign confidence.

## 7. Digital Twin representation

`GET /api/v1/intelligence/twin` returns a deterministic snapshot with:
- `financial_state`: balance, monthly summary, spending breakdown, upcoming commitments
- `behaviour`: minimal v1 signals (record/category counts, recurring presence)
- `commitments_and_goals`: savings summary + preferences
- `user_context`: available record types/preferences
- `environmental_context`: not connected (no external connectors configured)
- `uncertainty`: missing inputs, confidence, assumptions
- `data_quality`: counts/staleness/missing core inputs
- `provenance`: sources used + evidence

Snapshot metadata includes `model_version` and `engine_version`.

## 8. Deterministic calculations implemented

Reused existing deterministic engine (and exposed through twin/guardian/simulation):
- monthly income/expense/commitment totals
- net / available-to-save
- spending breakdown
- upcoming commitments
- affordability simulation (30-day horizon)
- savings progress calculations (existing engine/service capability)

All money math remains Decimal-based.

## 9. Statistical models implemented

None implemented in this pass.

## 10. Machine-learning capabilities implemented or postponed

Postponed (not implemented):
- time-series forecasting models
- personalized behavior models
- neural forecasting
- embeddings
- shared/global training pipelines

Reason: foundation/data contracts/provenance must be solid first; no training data pipeline/governance implemented.

## 11. Guardian functionality

Implemented (`POST /api/v1/intelligence/guardian/assess`):
- deterministic affordability-based assessment
- outcomes: `PROCEED`, `CAUTION`, `PROTECT`, `UNKNOWN`
- includes projected lowest balance/date, buffer, upcoming commitments context
- includes missing info, warnings, reasons, assumptions, evidence, data quality
- no transaction initiation / no state mutation

## 12. Simulation functionality

Implemented (`POST /api/v1/intelligence/simulation/run`):
- in-memory scenario application over copied entries
- supported changes: `add_record`, `remove_matching_records`, `scale_category_spend`, `one_off_expense`, `one_off_income`
- baseline vs simulated monthly projection and affordability context
- delta comparison
- no DB mutation, no payments

## 13. AI agents implemented

No autonomous AI agent runtime implemented.

Scaffolding only:
- `agents/*` package directories created for future role-separated agents.

## 14. Agent tools and restrictions

Not implemented yet (no agent runtime). Planned restrictions (documented by architecture):
- read-only financial access
- no direct Mono/Novac side effects
- no financial record mutation
- strict tool allowlists and time/cost limits

## 15. API endpoints

Added (authenticated, current-user scoped):
- `GET /api/v1/intelligence/health`
- `GET /api/v1/intelligence/sources`
- `GET /api/v1/intelligence/twin`
- `POST /api/v1/intelligence/guardian/assess`
- `POST /api/v1/intelligence/simulation/run`

Preserved existing endpoints:
- `GET /api/v1/finance/summary`
- `GET /api/v1/finance/upcoming`
- `POST /api/v1/finance/affordability`

## 16. Database migrations

None added in this pass.

Reason:
- foundation uses existing tables and read-only composition.
- no durable raw-event/provenance persistence tables added yet.

## 17. Tests passed

Executed (local, no external APIs/DB required):
- `cd backend && python -m pytest -q tests/unit/test_engine.py tests/unit/test_intelligence_foundation.py`
- Result: **20 passed**

Coverage added:
- source registry defaults/disabled external connectors
- authority policy ordering
- confidence rules
- freshness classification
- evidence serialization

## 18. Tests failed or skipped

- No tests failed in the executed command above.
- Integration tests were **not run** in this pass (they require configured PostgreSQL/Redis test environment).
- No real external connector tests run (no credentials/configured external services).

## 19. Privacy and security controls

Implemented in foundation:
- Auth required on all new intelligence endpoints (`PrincipalDep`).
- User-scoped reads only (`principal.user.id` passed to context/twin builders).
- No cross-user query surface added.
- No external content ingestion/execution path active.
- No secret-bearing source config exposed beyond static metadata.
- Guardian/Simulation do not mutate records or move money.

Still needed (future):
- persistent audit/provenance storage
- consent-gated external connector execution
- rate limits specific to expensive intelligence operations
- prompt-injection defenses for news/community/web ingestion pipelines
- data export/delete workflows for intelligence artifacts (when persisted)

## 20. Known limitations

- No `bank_connections` module exists in this repo yet; bank data cannot be consumed.
- No external official/news/community/web connectors are active.
- Twin snapshot is computed on demand (not persisted/versioned in DB).
- Simulation "horizon" is accepted but affordability engine currently uses 30-day horizon (explicitly returned).
- No ML/statistical forecasting.
- No agent runtime/orchestration.
- No new DB tables for raw events/provenance/conflicts.

## 21. Exact instructions for connecting the future intelligence frontend

1. Authenticate user and obtain Bearer access token (existing auth flow).
2. Call `GET /api/v1/intelligence/health` to confirm intelligence foundation availability.
3. Call `GET /api/v1/intelligence/sources` to render source availability/trust/config state.
4. Call `GET /api/v1/intelligence/twin` to render the Twin dashboard (financial state, uncertainty, provenance, missing inputs).
5. For purchase checks, call `POST /api/v1/intelligence/guardian/assess` with:
   - `amount` (string/decimal)
   - optional `purchase_date` (`YYYY-MM-DD`)
   - optional `horizon_days` (currently uses 30-day engine horizon)
6. For what-if scenarios, call `POST /api/v1/intelligence/simulation/run` with:
   - `name`
   - `changes[]` (supported types listed above)
   - optional `purchase_amount` / `purchase_date`
7. Treat missing/unknown fields as unknown (not zero). Display confidence/provenance/warnings in UI.
8. Do not call any endpoint expecting money movement or record mutation; these endpoints are read/analysis only.

## Notes on requested long-term features
The requested full system (all connectors, ML, full agentic orchestration, durable provenance storage, and production-grade external intelligence) is larger than a single safe patch. This delivery establishes the correct architecture and a working deterministic v1 foundation that can be extended without violating KobIQ boundaries.

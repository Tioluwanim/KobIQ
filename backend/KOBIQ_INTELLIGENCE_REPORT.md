# KobIQ Intelligence Engine - Implementation Report

## 1. Implemented intelligence architecture

The deterministic foundation is isolated under `app/modules/intelligence/`. It includes source registration and policies, provenance and confidence primitives, financial context loading, Twin snapshots, Guardian assessment, simulation, and versioned API routes.

The existing `financial_profiles`, `payments`, and `savings` modules remain the ownership and storage boundaries. Intelligence code reads those modules and never initiates transactions or mutates financial records.

## 2. Data sources integrated

- User financial records, balance snapshots, and preferences: integrated and read-only.
- Confirmed KobIQ payment orders and savings activity: integrated and read-only.
- KobIQ opportunities: source-registered; no external retrieval implemented.
- Connected bank transactions: registered as a disabled provider-independent contract. There is no `bank_connections` implementation in the repository.
- Official sources: source-registered but disabled.
- News RSS: source-registered but disabled.
- Public community sources: source-registered but disabled.
- Approved public web sources: source-registered but disabled.

## 3. Source connectors requiring credentials

No external connector is currently operational. `bank.transactions` requires a future bank-connection credential/consent implementation. Official, news, community, and web connectors require source-specific configuration and approved endpoints. Mono must remain behind a future `bank_connections` provider-independent contract and must not be called by Intelligence code.

## 4. Data pipeline stages completed

- Source registration and authority policies: implemented.
- Internal user/platform context loading: implemented.
- Provenance/confidence primitives: implemented.
- Raw-event interface shape: implemented only as an append-only in-memory placeholder.
- Normalisation primitives for financial records: implemented.
- Freshness and confidence checks: implemented.
- Deterministic feature extraction: recurring/irregular financial behaviour signals are implemented.
- Twin snapshot generation: implemented.
- Model and service consumption: implemented.
- Database-backed snapshots, schedulers, external ingestion, conflict persistence, and feedback persistence: postponed.

## 5. Data normalisation strategy

The existing financial profile service normalizes records into the engine's `Entry` model with kind, category, amount, `Decimal` arithmetic, frequency, start/end dates, and uncertainty flags. Dates use Nigeria-facing application dates. Missing values remain `None` or unknown; absent user declarations are not converted to zero.

## 6. Provenance and confidence methodology

Source kinds, claim statuses, trust levels, evidence references, publication/retrieval/event timestamps, and rule-based confidence levels are represented in `provenance/evidence.py`. Confidence is currently derived conservatively from data presence, freshness, partial history, and stale or estimated records. External sources are not assigned verified-fact status merely because a source item exists.

## 7. Digital Twin representation

The Twin snapshot contains financial state, monthly totals and spending breakdown, upcoming commitments, savings and preferences, behaviour signals, data quality, uncertainty, assumptions, evidence, and source usage. It is derived on demand from versioned code and existing records. Persistent snapshot history and database-backed reproducible replay are not implemented yet.

Snapshot model version: `twin-deterministic-v1`. Engine version: `finance-engine-v1`.

## 8. Deterministic calculations implemented

- Exact `Decimal` monthly totals.
- Daily, weekly, monthly, and yearly recurrence.
- Month-end-safe recurrence.
- Missing vs declared-zero handling.
- Spending breakdown.
- Upcoming commitments.
- 7–90-day affordability horizons.
- Lowest projected balance.
- Savings progress and required weekly savings.
- Buffer and stale-data warnings.
- Irregular income and unconfirmed income handling.

## 9. Statistical models implemented

No statistical forecast distribution or trained statistical model is implemented. The available behaviour model consists of conservative rule-based recurrence and irregular-income signals, not fitted predictions.

## 10. Machine-learning capabilities

No machine-learning or neural model is implemented or trained. Shared/global private-data training is not enabled.

## 11. Guardian functionality

Guardian returns `PROCEED`, `CAUTION`, `PROTECT`, or `UNKNOWN`. It uses deterministic affordability calculations, exposes reasons, missing inputs, warnings, evidence, projected lowest balance, upcoming commitments, and assumptions. Guardian has no transaction or money-movement capability.

## 12. Simulation functionality

Simulation applies named, explicit changes to an in-memory copy of entries. Supported changes include adding/removing records, category spend scaling, one-off income/expenses, and affordability comparison. It never persists scenario changes or initiates payments.

## 13. AI agents implemented

No autonomous LLM agent runtime is implemented. The repository has agent package boundaries and the deterministic Financial Analysis/Guardian/Simulation services, but no independent agent that fetches, calculates, or acts.

## 14. Agent tools and restrictions

No production agent tool registry or agent orchestrator is implemented. Planned tools must remain read-only for financial operations and must enforce ownership, explicit consent, bounded execution, source restrictions, and audit logging.

## 15. API endpoints

- `GET /api/v1/intelligence/sources`
- `GET /api/v1/intelligence/twin`
- `POST /api/v1/intelligence/guardian/assess`
- `POST /api/v1/intelligence/simulation/run`
- `GET /api/v1/intelligence/health`
- Existing deterministic finance endpoints remain at `/api/v1/finance/*`.

All intelligence routes use existing authentication dependencies and user-scoped database queries.

## 16. Database migrations

No intelligence-specific database migration is required by the current implementation. The existing financial profile migration provides user records, balance snapshots, and preferences. Persistent raw events, Twin history, conflicts, reconciliations, and external source records require future migrations.

## 17. Tests passed

Run during implementation:

- Intelligence foundation tests: 8 targeted tests passed.
- Deterministic engine tests: 12 targeted tests passed.
- After horizon and behaviour changes: run the focused test command before delivery.

## 18. Tests failed or skipped

No existing test failure is known from targeted execution. External API integration tests are not run because no approved credentials or live connector configuration are present. Database integration tests require PostgreSQL/Redis test infrastructure and remain separate.

## 19. Privacy and security controls

- User ownership is enforced by existing principal and database query scoping.
- Intelligence calculations do not write financial records or move money.
- Manual and platform sources require no external access.
- External source registration is disabled by default.
- External content is not treated as instructions or verified fact.
- The source architecture preserves consent and credential requirements.
- Sensitive raw external payload persistence is not implemented.

## 20. Known limitations

- No live bank, official, RSS, community, or web connector.
- No persistent Twin snapshot history.
- No persistent raw-event/provenance store.
- No duplicate or cross-source reconciliation database.
- No statistical forecasting or anomaly model.
- No LLM agent runtime.
- Guardian affordability uses existing profile records and a balance snapshot; it does not consume live bank balances.
- The default affordability horizon is 30 days; API-requested 7–90-day values are now passed to the engine.
- Behaviour detection is intentionally minimal.

## 21. Frontend integration

Call the authenticated endpoints under `/api/v1/intelligence/*`. Send the Firebase bearer token used by the existing API.

- Poll or refresh `GET /twin` for current deterministic state.
- Display `uncertainty`, `data_quality`, `provenance`, and `missing_inputs` explicitly.
- Call `POST /guardian/assess` with `amount`, optional `purchase_date`, and `horizon_days`.
- Treat `PROCEED`, `CAUTION`, `PROTECT`, and `UNKNOWN` as decision support, not approval.
- Call `POST /simulation/run` with the documented change payload types; show `baseline`, `scenario`, `simulated`, and `comparison`.
- Do not infer that external context is connected merely because source names appear in `/sources`; inspect `enabled`, credentials, and metadata status.

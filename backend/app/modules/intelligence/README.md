# KobIQ Intelligence Engine (Foundation)

This module contains the KobIQ Intelligence Engine. It is the only backend location for intelligence/twin/guardian/simulation/agent logic.

## Current status (implemented foundation)

Implemented now (deterministic, no external credentials required):
- Source registry with trust/permission metadata (`source_registry/`).
- Provenance/confidence primitives (`provenance/`).
- Financial context builder reading existing KobIQ data through module services/models (`context/`).
- Personal Financial Digital Twin snapshot builder (`twin/state/model.py`).
- Guardian decision support using deterministic engine (`guardian/service.py`).
- Deterministic simulation sandbox (`simulation/service.py`).
- Intelligence API routes (`api/routes.py`) exposed under `/api/v1/intelligence/*`.
- Legacy deterministic finance endpoints remain under `/api/v1/finance/*`.

## Dependency boundaries

The Intelligence Engine may consume:
- `financial_profiles` records/balance/preferences via service interfaces.
- `payments` confirmed platform records (read-only).
- `savings` records (read-only).
- `bank_connections` records only for active connections with granted consent.
- `opportunities` records (read-only; published entries only where applicable).

It must NOT:
- call Mono/provider APIs directly (bank data comes via the existing `bank_connections` module).
- initiate Novac transactions.
- mutate user financial records as a side effect of intelligence calls.
- bypass auth/ownership checks.
- treat the current bounded bank transaction sample as a complete financial history.

## Data source layers (registered)

1. User-provided financial/context data (enabled, internal)
2. Connected bank data (read-only summaries from `bank_connections`, only with active consent)
3. KobIQ platform data (enabled, internal)
4. Official/structured external sources (registered, disabled/config required)
5. News sources (registered, disabled/config required)
6. Public community sources (registered, disabled/config required)
7. Broader approved web sources (registered, disabled/config required)

## Twin snapshot

`GET /api/v1/intelligence/twin` returns a deterministic snapshot containing:
- financial state (balance, monthly summary, spending breakdown, upcoming commitments)
- behaviour signals (minimal v1)
- commitments/goals context (savings + preferences)
- user context (what record types exist)
- environmental context (currently not connected)
- uncertainty/confidence/assumptions
- provenance/evidence and source usage

## Guardian

`POST /api/v1/intelligence/guardian/assess`
- Input: amount, optional purchase_date, horizon_days (v1 uses 30-day engine horizon)
- Output: PROCEED / CAUTION / PROTECT / UNKNOWN
- Uses deterministic `engine.affordability()`
- Includes reasons, missing info, warnings, assumptions, evidence
- No money movement

## Simulation

`POST /api/v1/intelligence/simulation/run`
- Runs scenario changes on an in-memory copy of entries.
- Never writes to DB.
- Returns baseline vs simulated monthly projection and affordability context.
- Unsupported change types are rejected per-change.

## Math-first rule

Deterministic engine (`engine.py`) performs financial calculations.
Guardian/Simulation/Twin compose those calculations.
No LLM is used for numeric decisions.

## Not implemented yet (future stages)

- Persistent raw event/provenance tables and migrations
- Complete bank-ledger ingestion for deterministic calculations (current bank sync/context is bounded)
- Official/news/community/web connectors with scheduling and credentials
- Conflict resolution persistence and entity resolution
- Statistical/ML forecasting models
- Agent orchestration/runtime with tool restrictions and audit
- User-facing context collection flows beyond existing profile/preferences

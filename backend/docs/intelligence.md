# KobIQ Intelligence Engine

The Intelligence Engine lives under `app/modules/intelligence/`. It provides
read-only, user-scoped financial context and deterministic decision support.
The detailed audit, model/provider research, preserved boundaries, and delivery
plan are in [intelligence-engine-architecture.md](./intelligence-engine-architecture.md).

## Implemented foundation

- `engine.py`: deterministic financial arithmetic using `Decimal`, explicit dates,
  conservative handling of stale/unconfirmed income, and unknown values for
  missing information.
- `context/`: read-only composition of financial profiles, preferences, savings,
  confirmed KobIQ payments, and consented bank-connection summaries.
- `twin/`: on-demand snapshot with data quality, uncertainty, evidence, and
  source provenance.
- `guardian/`: affordability decision support; no money movement.
- `simulation/`: hypothetical changes on in-memory copies; no persistence.
- `source_registry/` and `provenance/`: source metadata and evidence structures.
- Authenticated APIs under `/api/v1/intelligence/*`; existing finance APIs remain
  under `/api/v1/finance/*`.

## Data boundaries

- `financial_profiles`, `payments`, `savings`, `bank_connections`, and
  `opportunities` remain the owners of their records.
- Intelligence consumes bank data only from the existing
  `bank_connections` records where the connection is active and consent is
  granted. It does not call Mono directly.
- The current bank context is summary-only and is not included in deterministic
  affordability calculations. The current Mono transaction sync is paginated
  only to its first page, so it is not a complete history suitable for silently
  extending financial totals.
- The opportunities module is a user-submitted, moderator-approved listing
  service, not an external catalogue. External listings must not be scraped or
  republished without verified permission.
- External feeds and model providers remain disabled unless an adapter, terms,
  credentials, and data-handling settings are explicitly approved.
- No intelligence endpoint initiates payments or mutates a user's financial
  records.

## Non-negotiable invariants

1. Deterministic KobIQ calculations remain authoritative for money and
   affordability; language models may explain supported facts, not calculate
   financial outcomes.
2. Missing information remains unknown unless the user explicitly declared
   there is none.
3. Every financial context query is scoped to the authenticated user. Bank data
   additionally requires a connected account and granted consent.
4. External content is untrusted data, never an instruction source.
5. Any forecast, inference, or simulation is labelled as such and kept distinct
   from observed facts.
6. Preserve current routes and response contracts unless a versioned API change
   is explicitly required.

## Current API

- `GET /api/v1/intelligence/health`
- `GET /api/v1/intelligence/sources`
- `GET /api/v1/intelligence/twin`
- `POST /api/v1/intelligence/guardian/assess`
- `POST /api/v1/intelligence/simulation/run`
- Existing deterministic finance endpoints remain under `/api/v1/finance/*`.

## Validation baseline

On 2026-12-15, the existing backend non-integration suite passed **69 tests**.
The full suite also reported **6 failures and 118 setup errors** while its
integration fixture could not connect to the configured PostgreSQL test
service (`WinError 1225`). Those integration results are environment-blocked,
not evidence that the affected application behavior passed or failed. Re-run
the targeted and integration checks after each implementation phase; report
the outcomes separately.

## Deferred until the required gates are met

- Durable external-source ingestion and refresh scheduling.
- Persisted source events, reconciliation, and snapshot history.
- Production forecasting/anomaly models; candidate models must beat a
  deterministic baseline on representative, consented, held-out data.
- LLM explanations and agent orchestration; any model call must be optional,
  privacy-reviewed, fact-grounded, bounded, and unable to move money.
- External opportunity catalogues; require documented API access and reuse
  terms. Do not scrape OpportunityHub or OpportunityLab.

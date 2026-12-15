# KobIQ Intelligence Engine

The Intelligence Engine extends the existing deterministic backend. It reads financial
source-of-truth data from KobIQ modules and never initiates payments, changes bank connections,
or writes financial-profile records.

## Status key

- **COMPLETE**: implemented and verified for the stated scope.
- **PARTIAL**: implemented with explicit limitations.
- **MOCKED**: exercised only with local or synthetic test inputs.
- **BLOCKED**: cannot be verified because a required dependency or permission is unavailable.
- **NOT IMPLEMENTED**: no working implementation.

## Current status

| Area | Status | Scope |
|---|---|---|
| Deterministic financial engine and legacy finance APIs | COMPLETE | Existing Decimal arithmetic and contracts preserved. |
| Existing Twin, purchase Guardian and simulation | COMPLETE | Existing deterministic behavior remains authoritative. |
| Typed canonical event contract | COMPLETE | Unknown values remain unknown; timestamps require timezone information. |
| Internal event ingestion and normalized persistence | PARTIAL | User-scoped records, payment orders and savings contributions; no external connectors or Mono-ledger totals. |
| Raw event fingerprints, provenance and run history | PARTIAL | Source references and hashes are persisted; sensitive raw provider payloads are intentionally not copied. |
| Persistent Twin snapshot/history | PARTIAL | On-demand snapshots are idempotent and retained for at most 365 days/100 per user. |
| Durable Twin refresh | PARTIAL | Reuses the PostgreSQL payment job table and worker; worker deployment must be enabled. |
| Forecast baselines | PARTIAL | Chronological naive, rolling-median and seasonal-naive options cover confirmed KobIQ payment outflows only. No neural forecast model is selected. |
| Guardian event anomaly assessments | PARTIAL | Robust personal amount comparison requires verified history; no fraud claim or labeled accuracy claim. |
| Simulation history | PARTIAL | Results are stored as hypothetical; original source records remain unchanged. |
| Opportunity recommendations | PARTIAL | Transparent text-overlap ranking over published KobIQ listings; eligibility always requires review. |
| Mono integration | BLOCKED for intelligence ingestion | Existing bank module remains the adapter; amount mapping and full history are not accepted as complete. |
| LLM/provider runtime and multi-agent Copilot | NOT IMPLEMENTED | No provider is selected, configured or called. |
| External opportunity/news/economic feeds | NOT IMPLEMENTED | No scraping or unapproved data reuse. |

## Preserved boundaries

- `app/modules/intelligence/engine.py` remains the only financial arithmetic authority.
- `financial_profiles`, `payments`, `savings`, `bank_connections`, and `opportunities` remain owners
  of their existing records.
- Financial-profile commitments/recurring records are assertions, not transaction rows.
- Savings contributions are goal progress, not general expenses.
- Payment orders, bank transactions and self-reported records are not automatically reconciled or
  double-counted.
- Bank transaction summaries do not enter forecast or affordability totals.
- All new history and event reads are scoped to the authenticated user.

## API

The original `/api/v1/intelligence/health`, `/sources`, `/twin`,
`/guardian/assess`, and `/simulation/run` routes remain. New routes are documented in
[api.md](./api.md).

## Architecture and validation

- [architecture.md](./architecture.md)
- [data-pipeline.md](./data-pipeline.md)
- [data-models.md](./data-models.md)
- [twin.md](./twin.md)
- [forecasting.md](./forecasting.md)
- [guardian.md](./guardian.md)
- [simulation.md](./simulation.md)
- [opportunity-engine.md](./opportunity-engine.md)
- [agents.md](./agents.md)
- [security.md](./security.md)
- [model-research.md](./model-research.md)
- [evaluation.md](./evaluation.md)
- [implementation-report.md](./implementation-report.md)
- [zelta-analysis.md](./zelta-analysis.md)

# KobIQ Intelligence Engine Audit Report

**Audit date:** 2026-12-15  
**Branch:** `work/intelligence-engine-20261215`  
**Status:** architecture and source audit completed; further implementation/validation remains.

## What exists

The backend already has a deterministic Intelligence Engine under
`app/modules/intelligence/`: a `Decimal`-based financial engine, read-only context composition,
on-demand Twin snapshots, Guardian affordability decisions, in-memory simulation, provenance,
source metadata, and authenticated endpoints. The existing financial profile, payment, savings,
bank-connection, and opportunity modules remain the owners of their data.

`bank_connections` is implemented (including Mono, consent records, persisted accounts and
transactions, service, routes, and migration `0009`). Intelligence reads only existing connected
records with granted consent; it does not call Mono directly. The Twin includes compact bank
summaries, but those summaries are not included in deterministic affordability arithmetic. The
bank sync currently fetches page 1 and the context reads a bounded sample, so it is not a complete
transaction history.

The opportunities module is a user-submitted, moderator-approved listing service. It is not an
external verified opportunity catalogue. Public OpportunityHub terms prohibit scraping, and
OpportunityLab terms prohibit automated collection without permission. Joporas advertises an API,
but full data-reuse terms, quotas, and production guarantees were not verified.

No persisted Intelligence Engine event/snapshot history, scheduled ingestion worker, ML model,
or production LLM/agent runtime is configured.

## ZELTA findings

The read-only ZELTA checkout inspected was commit `c5bcc2c`. The legacy `brain/` uses LangGraph
for market/news sentiment, stress, bias, Bayesian trading signals, Kelly allocations, and Sharpe
scoring. Its pipeline uses floating-point wallet values, fabricates a default wallet when input
is missing, and can return exception text in a success-shaped response. These trading rules and
fallbacks are not suitable for KobIQ's student financial safety decisions.

Reusable ideas in ZELTA's newer code include separation of observed/inferred/context/simulated
facts, explicit `as_of` handling, strict typed read-only tools with permissions, provenance,
deterministic explanation fallbacks, and checking generated numbers against tool facts.
ZELTA's own Mono adapter documents its routes and field mappings as unverified, stays marked
non-live, and its consent/audit stores are in-memory scaffolding. No ZELTA tests were executed as
part of this audit.

## Decisions and preserved boundaries

- Keep KobIQ's deterministic `engine.py` as the sole arithmetic/affordability authority.
- Do not replace current APIs or the financial-profile/payment/savings/bank/opportunity
  ownership boundaries.
- Do not use page-limited bank records as a complete ledger.
- Keep external context, model forecasts, and simulations distinct from observed facts.
- Require source permission, documented terms, consent, and retention decisions before any
  external ingestion or hosted model call.
- Do not scrape OpportunityHub or OpportunityLab.
- Do not enable an LLM or external provider by default; no model may move money or invent facts.

The evidence, architecture, model/provider comparison, source links, and phased plan are in
[backend/docs/intelligence-engine-architecture.md](docs/intelligence-engine-architecture.md).
The implementation boundary and current endpoint summary are in
[backend/docs/intelligence.md](docs/intelligence.md).

## Validation baseline (before this audit's small source-registry correction)

- Existing backend non-integration pytest suite: **69 passed**, one Starlette deprecation warning.
- Full pytest suite: **69 passed, 6 failed, 118 setup errors**. Integration setup could not
  connect to PostgreSQL (`WinError 1225`); the six failures were database integration checks.
- These integration results do not establish that the affected application behavior passed or
  failed.
- ZELTA tests and live external provider integrations were not run.

## Validation after documentation and registry changes

- `tests/unit/test_intelligence_foundation.py`: **3 passed**.
- Ruff on `app/modules/intelligence` and the focused test: **passed**.
- Full unit suite, mypy, migration checks, and integration tests must be rerun after implementation
  changes; no full implementation-completion claim is made here.

## Not validated / not claimed

- No full bank history ingestion, reconciliation, or bank-backed affordability.
- No external opportunity feed, model API, LLM explanation, or model-specific benchmark.
- No durable job scheduling, raw-event store, or snapshot history.
- No completed PostgreSQL/Redis integration test run.
- No deployment, push, live financial transaction, or external provider credentials were used.

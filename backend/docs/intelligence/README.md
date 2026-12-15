# Intelligence Docs (Foundation)

This folder documents the KobIQ Intelligence Engine foundation implemented in this change.

## Status legend
- **Implemented**: present in code and wired.
- **Partially implemented**: scaffolding exists, limited behavior.
- **Planned**: not implemented.

## Implemented
- Deterministic finance engine (`app/modules/intelligence/engine.py`) and legacy `/api/v1/finance/*` routes.
- Source registry + authority policies.
- Provenance/evidence/confidence primitives (rule-based).
- Financial context builder from existing user/platform records.
- Twin snapshot endpoint (`GET /api/v1/intelligence/twin`).
- Guardian assessment endpoint (`POST /api/v1/intelligence/guardian/assess`).
- Simulation endpoint (`POST /api/v1/intelligence/simulation/run`).
- Intelligence health/source registry endpoints.

## Partially implemented
- Data pipeline package structure (folders/contracts) without external connector runtime/scheduler.
- Environmental context slot in twin (returns not_connected).
- Validation/provenance storage abstractions (in-memory/dataclass only).

## Planned / not configured
- Mono/bank connection contract consumption (no `bank_connections` module in this repo).
- Official/news/community/web ingestion connectors.
- Durable raw-event/provenance DB tables.
- ML/statistical forecasting models.
- Multi-agent runtime and orchestration.

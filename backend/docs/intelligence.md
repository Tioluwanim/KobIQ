# Intelligence Boundary

All intelligence-related functionality belongs under `app/modules/intelligence/`.

## Implemented (foundation)
- Deterministic calculation engine (`engine.py`): monthly summary, upcoming commitments, affordability, spending breakdown.
- Source registry and source authority policies (`source_registry/`).
- Provenance/evidence/confidence primitives (`provenance/`).
- Read-only financial context builder from existing KobIQ modules (`context/`).
- Personal Financial Digital Twin snapshot builder (`twin/state/model.py`).
- Guardian decision support (`guardian/service.py`) using deterministic engine.
- Deterministic simulation sandbox (`simulation/service.py`) with no DB mutation.
- Intelligence API (`api/routes.py`):
  - `GET /api/v1/intelligence/health`
  - `GET /api/v1/intelligence/sources`
  - `GET /api/v1/intelligence/twin`
  - `POST /api/v1/intelligence/guardian/assess`
  - `POST /api/v1/intelligence/simulation/run`

Legacy endpoints remain:
- `GET /api/v1/finance/summary`
- `GET /api/v1/finance/upcoming`
- `POST /api/v1/finance/affordability`

## Explicitly not implemented / not configured
- Direct Mono integration (no `bank_connections` module in this repo yet; bank source is registered as disabled contract).
- External news/community/web/official connectors (registered, disabled).
- Raw event/provenance persistence tables/migrations.
- ML/statistical forecasting models.
- Autonomous agents with tool execution/runtime.
- Any money movement or automatic financial record mutation.

## Rules
- Math first. AI explains. Humans decide.
- Missing information is unknown, not zero (unless declared none).
- External content is untrusted input and never system instructions.
- All intelligence endpoints are authenticated and user-scoped.

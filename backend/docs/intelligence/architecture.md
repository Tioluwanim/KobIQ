# Architecture

## Boundary
All intelligence code lives under `backend/app/modules/intelligence/`.

## Layers (foundation)
- `source_registry/`: configured source metadata, trust, permissions, enablement.
- `provenance/`: evidence/confidence primitives.
- `context/`: read-only assembly of user financial/platform context.
- `twin/`: deterministic snapshot model.
- `guardian/`: decision support over deterministic engine.
- `simulation/`: in-memory what-if scenarios.
- `api/`: authenticated API routes.
- `ingestion/normalization/validation/storage/pipeline/agents/orchestration/evaluation`: scaffolding for next stages.

## Runtime dependencies (current)
- Reads financial profile data via `financial_profiles.service`.
- Reads payments/savings aggregates from existing models.
- Uses existing auth dependency (`PrincipalDep`) and DB session dependency.

## No-go boundaries
- No direct Mono calls.
- No Novac initiation.
- No mutation of financial records.
- No cross-user access.

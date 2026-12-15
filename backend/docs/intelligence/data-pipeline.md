# Data Pipeline (Foundation)

## Implemented now
- Source registration/config metadata.
- In-memory raw-event shape (`storage/raw_events/store.py`).
- Normalized financial record dataclass.
- Freshness check utility.
- Context build stage from internal sources.

## Pipeline stages (target)
1. Source registration
2. Ingestion
3. Raw event capture
4. Parsing/extraction
5. Normalization
6. Validation
7. Enrichment
8. Feature extraction
9. Twin update
10. Model/agent consumption
11. Feedback

## Current execution path
For `/api/v1/intelligence/twin`:
- load financial context (internal user/platform sources)
- run deterministic calculations (`engine.py`)
- assemble snapshot with uncertainty/provenance
- return read-only JSON

No external network ingestion runs in this foundation.

# Architecture

## Ownership and runtime path

```text
Authenticated user
  ├─ existing source modules (financial profiles, payments, savings, bank connections)
  ├─ existing deterministic context and finance engine
  ├─ typed internal-event pipeline -> PostgreSQL event/provenance index
  ├─ Twin snapshot -> idempotent PostgreSQL history
  ├─ rolling-origin payment outflow baseline
  ├─ deterministic purchase assessment / verified-event review
  ├─ isolated simulation -> hypothetical history
  └─ published opportunity catalogue -> transparent rule ranking

POST /api/v1/intelligence/twin/refresh
  -> existing durable_jobs table
  -> scripts.payment_worker (same worker as payment verification)
  -> event index -> Twin snapshot history
```

The Intelligence Engine is a consumer and derived-index owner, not a replacement for financial
source modules. `engine.py` continues to own money calculations. Stored forecasts, event scores and
scenario results are separate from confirmed source facts.

## Modules

- `context/`: read-only composition from existing source modules.
- `normalization/`: strict canonical `FinancialEvent`.
- `pipeline/`: idempotent, user-scoped internal-source extraction and event upserts.
- `storage/models.py`: event fingerprints, normalized event index, run log, Twin snapshots,
  Guardian assessments and hypothetical simulation runs.
- `twin/state/`: existing compatible deterministic snapshot builder.
- `twin/snapshots/`: user-scoped versioned history, refresh jobs and bounded retention.
- `twin/forecasting/`: Decimal baselines and rolling-origin metrics for a narrow payment series.
- `guardian/`: existing affordability service and separate event-review scoring.
- `simulation/`: unchanged simulation calculations plus separate hypothetical history.
- `agents/opportunities/matching.py`: transparent ranking over the existing public catalogue.
- `api/`: authenticated APIs; the existing five endpoints remain additive-compatible.

## Boundaries and limitations

- No Mono call was added. The existing page-limited bank source remains outside the canonical
  payment forecast.
- No general external ingestion scheduler, LLM provider, embeddings, reranker or agent supervisor
  is configured.
- The polling worker shares existing `durable_jobs`; its container service is added to the backend
  Compose stack. Production deployments must run at least one worker.
- Snapshot retention is limited to 365 days and 100 snapshots per user. Account deletion cascades
  through the intelligence tables.
- Financial event rows and assessment history currently rely on account deletion for deletion;
  configurable event-level retention/export workflows are not implemented.

See the [implementation report](./implementation-report.md) for phase/test status.

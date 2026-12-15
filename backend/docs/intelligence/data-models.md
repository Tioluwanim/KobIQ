# Intelligence Data Models

Alembic revision `0010` creates:

| Table | Role | Key boundaries |
|---|---|---|
| `intelligence_raw_events` | Source reference, payload hash, schema version and verification metadata | Unique user/source/capture hash; no copied raw provider payload |
| `intelligence_financial_events` | Derived canonical event index | Unique user/source/idempotency key; nullable unknown amount/currency |
| `intelligence_pipeline_runs` | Internal batch status and counts | User-scoped; bounded error type; optional durable job reference |
| `intelligence_twin_snapshots` | Versioned JSON snapshot and provenance/data quality | Unique user/snapshot hash; user and creation indexes |
| `intelligence_guardian_assessments` | Purchase/event assessment history and lifecycle timestamps | User-scoped idempotency; event association only for event assessments |
| `intelligence_simulation_runs` | Hypothetical request/result history | User-scoped idempotency and fixed `HYPOTHETICAL` status |

Financial sources remain in `financial_records`, `payment_orders`, `savings_contributions`,
`bank_transactions` and `opportunities`. Intelligence rows are derived indexes. User foreign keys
cascade on account deletion; raw event references are set null when removed.

Snapshot retention is currently 365 days and at most 100 records per user. Event, Guardian and
simulation retention is account-deletion-bound; configurable per-user erasure/export APIs and
independent retention jobs are **NOT IMPLEMENTED**.

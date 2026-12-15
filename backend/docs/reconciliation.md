# Reconciliation

Payment reconciliation uses PostgreSQL `durable_jobs` rather than FastAPI background tasks.

Jobs contain:

- type and deduplication key
- JSON payload
- status
- retry schedule
- lease timestamps
- attempt count
- maximum attempts
- last error

The worker claims one available job with row-level locking and `SKIP LOCKED`, re-verifies the original provider reference, and applies backoff on failure. Jobs reaching the maximum attempt count become `DEAD_LETTER` and require operational/manual review.

Workers can restart without losing pending rows. New payment-financial operations must reconcile the original reference before retry or fulfilment.

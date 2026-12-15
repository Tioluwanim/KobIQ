# Data Pipeline

## Implemented internal pipeline

`pipeline.service.ingest_internal_events(session, user_id)` scans the authenticated user's
financial-profile records, payment orders and savings contributions. It normalizes them through
the typed event contract, writes a source-reference/hash row and upserts the derived event index
under `(user_id, source_id, idempotency_key)`. A durable pipeline-run row tracks success/failure
and event counts. Repeated ingestion is idempotent; stale derived references are removed when
source records are no longer present.

The API never accepts another user's identifier for ingestion. Twin refresh is available to the
authenticated user and executes on the existing PostgreSQL `durable_jobs` worker.

## Canonical event mapping

- Financial profile income/expense/commitment records preserve their assertion semantics. A
  recurring expense remains `RECURRING_EXPENSE`; it is not expanded into transactions.
- Payment orders are retained in their payment state. Only `SUCCEEDED` carries an outflow
  direction. Refunds and reversals are distinct event types; unresolved direction is `null`.
- Savings contribution rows carry a `SAVINGS_CONTRIBUTION` event and no cashflow direction.
  Self-reported, payment-confirmed and voided states remain distinct.
- Unknown amount and currency remain `null`; all known money values use `Decimal` and explicit
  currency. Event timestamps are timezone-aware.

## Raw-data and retention decision

The raw-event table stores source identifiers, source record references, schema version, payload
hash and verification metadata. It deliberately does not duplicate raw provider payloads,
credentials, bank narrations or account identifiers. The normalized event table stores only
source-owned derived fields and provenance. Account deletion cascades the rows. Twin snapshots
expire after 365 days and are capped at 100 per user.

## Not included

- External/API/RSS/webhook connectors, credentials, automated scraping or external-source retries.
- Mono transactions or balances as a complete ledger. Official Mono transaction docs specify
  amounts in the lowest currency denomination; the existing local mapper uses a heuristic
  conversion and has no sandbox verification in this change. The Intelligence pipeline therefore
  does not ingest those amounts.
- Cross-source transaction reconciliation, transfer matching or conflict adjudication.
- Event-triggered ingestion from every source-module mutation; refresh currently performs an
  explicit full user scan.

## Operational behavior

The durable worker reuses payment job leases, retry/backoff and dead-letter handling.
`INTELLIGENCE_TWIN_REFRESH` jobs are user-scoped and deduplicated while active. Pipeline errors
record an exception type, not exception contents or financial payloads. The worker must be run
alongside the API in any deployment that exposes refresh.

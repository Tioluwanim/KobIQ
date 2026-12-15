# Guardian

## Purchase affordability (preserved)

`POST /api/v1/intelligence/guardian/assess` remains the existing deterministic affordability
contract. It returns `PROCEED`, `CAUTION`, `PROTECT`, or `UNKNOWN` using the shared financial
engine, user balance, records, declared missing categories and safety buffer. The calculation does
not use an LLM or the event anomaly score. Its response is persisted separately without changing
the response shape.

## Event assessment (new, conservative)

`POST /api/v1/intelligence/guardian/events/{event_id}/assess` only loads the event for the
authenticated owner. A comparison is attempted only for timestamped, amount-known,
cash-direction-known events with a verified platform/payment status. The baseline uses up to 50
prior events from the same user, source, type, category, direction and currency.

- Fewer than 10 historical events or zero median absolute deviation produces `UNKNOWN`.
- Otherwise, a robust median/MAD deviation produces `NORMAL`, `MEDIUM_RISK` or `HIGH_RISK`.
- This is a review signal, not proof of fraud or authorization.
- The result records evidence references, freshness, baseline count, robust score, rule version
  and a suggested next step. A stable event+baseline fingerprint makes repeated assessments
  idempotent.
- Purchase, event-assessment history and acknowledge/resolve actions are user-scoped.

There is no labelled fraud dataset, anomaly model, notification system or measured precision,
recall, false-positive rate or detection delay. The event assessment is **PARTIAL**, not a fraud
monitor.

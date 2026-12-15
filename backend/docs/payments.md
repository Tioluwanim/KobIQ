# Payments

The payment module persists server-owned `PaymentOrder` records containing amount, NGN currency, references, status, idempotency key, expiry and completion metadata. It also stores immutable, deduplicated `PaymentEvent` records and durable jobs.

## Order creation

Creating a payment order requires a trusted backend amount. Frontend price data is not authoritative.

The unique PostgreSQL constraint `(user_id, idempotency_key)` prevents parallel duplicate orders. A replay with the same key and identical request returns the original order. A replay with a changed request returns HTTP 409.

## State model

- `CREATED`
- `PENDING`
- `SUCCEEDED`
- `FAILED`
- `UNKNOWN`
- `REVERSED`
- `REFUND_PENDING`
- `REFUNDED`

Transitions are controlled in `app/modules/payments/domain.py`. `UNKNOWN` requires reconciliation or manual review.

## Verification

Hosted checkout initiation creates `PENDING`. The verify route calls Novac using the secret key and only records success after all of these match:

- provider transaction reference
- order reference
- currency `NGN`
- verified amount
- expected order

Redirect returns and webhooks are not confirmation by themselves.

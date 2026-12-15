# Webhooks

`POST /api/v1/webhooks/novac` receives Novac collection notifications.

The receiver:

- filters the direct or trusted-proxy source IP against configured values
- reads no `X-Forwarded-For` value from an untrusted peer
- validates the payload shape
- computes a sanitised payload hash
- deduplicates events by provider reference, event type and notification type
- calls provider verification before changing a payment state
- acknowledges repeats with HTTP success

A webhook alone is not proof of success. The implementation also handles provider re-verification and leaves mismatch or unknown results in `UNKNOWN` for reconciliation/manual review.

The documented Novac source IP is `18.233.137.110`; configure `NOVAC_WEBHOOK_ALLOWED_IPS` according to current provider/network approval.

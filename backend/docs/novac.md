# Novac integration notes

## Implementation status

The backend now contains a dedicated Novac adapter and persistent payment ledger. Implemented:
- Hosted checkout initiation with public-key authentication.
- Secret-key verification before success is recorded.
- NGN amount, currency and provider-reference comparison.
- IP-filtered webhook reception with provider re-verification.
- PostgreSQL idempotency and immutable payment event deduplication.
- Durable reconciliation job storage and a separate payment worker.

The test-mode environment probe made real Novac calls. It successfully initiated NGN 100 checkout, confirmed duplicate-reference rejection, and verified the original reference with the secret key. No test-card payment or end-to-end collection was completed. The ordinary automated suite does not make live Novac calls. Bill catalogue/purchase/fulfilment, direct
card charging, payouts and virtual-account custody remain disabled until Novac fields, balances,
settlement and merchant permissions are verified in a live test environment.


Researched 12 December 2026. **No payment adapter exists yet and no call has been made to
Novac.** Sources are Novac's public docs, read through a summarising web reader (some stored
copies, weeks old), and the code of the official
[WooCommerce plugin](https://github.com/Novac-Finance/novac-woocommerce-plugin)
(commit `3fb190a`, 20 August 2026). The plugin's tests run against a fake Novac.

## Answers

| Question | Answer | Evidence | Confidence |
|---|---|---|---|
| Amount unit | Naira (major units), not kobo | Plugin sends the WooCommerce order total unconverted, compares it directly with the verified amount, and sets an NGN 100 minimum "in major units", which it says is confirmed against the API. Payout webhook sample is `"500.00"`. | High |
| Key to start checkout | Public key | Plugin code; [split payment and checkout guide](https://developer.novacpayment.com/docs/accept-payment/checkout/create-checkout-with-transaction-reference.md) | High |
| Key to verify | Secret key | Plugin code; [API keys](https://developer.novacpayment.com/docs/getting-started/obtain-api-keys.md) | High |
| Key to refund or pay out | Secret key | [API keys](https://developer.novacpayment.com/docs/getting-started/obtain-api-keys.md), [refund guide](https://developer.novacpayment.com/docs/accept-payment/manage-payment/refund-transaction.md). The plugin does neither, and the reference pages say "e.g. your public key". | Medium |
| Test vs live | Same base URL; key prefix selects (`nc_testpk_`, `nc_testsk_`, `nc_livepk_`, `nc_livesk_`) | Plugin; [environments](https://developer.novacpayment.com/docs/api-basics/environment.md) | High |
| Test keys before KYC | Yes. Live keys and payouts need KYC | [create account](https://developer.novacpayment.com/docs/getting-started/create-merchant-account.md) | Docs only |
| Webhook signature | None documented or implemented | [webhooks](https://developer.novacpayment.com/docs/api-basics/webhooks.md); the plugin relies on the IP allowlist and has a TODO to ask Novac | High that none is documented |
| Duplicate reference, safe retry | **Unknown** | Not in docs. The plugin creates a new reference per attempt. | None |

## Endpoints (base `https://api.novacpayment.com/api/v1/`)

| Use | Call | Notes |
|---|---|---|
| Start checkout | `POST initiate` | `transactionReference` 16 to 50 characters; returns `paymentRedirectUrl` |
| Verify checkout | `GET checkout/{ref}/verify` | The one the plugin uses |
| Refund, full | `POST refund` | `reference` |
| Refund, partial | `POST partial-refund` | `reference`, `amount` |
| Refund status | `GET refund/{reference}` | Only `pending` appears in examples |
| Payout | `POST transfers` | Reference 10 to 50 characters |
| Payout status | `GET transfers/{reference}` | `pending`, `successful`, `failed` |
| Virtual account | `POST virtual-account`, `GET virtual-accounts/{accountNumber}` | No response schema published |

The docs also list `GET checkout/transaction/{ref}` and `GET transaction/{ref}/verify`, with no
response schema and no stated difference. Do not use them without a reason.

## Behaviour that shapes the design

- **Amounts:** `amount` is the price; `chargedAmount` and `transactionFee` can differ, because
  [fees](https://developer.novacpayment.com/docs/getting-started/payment-preference.md) may be
  paid by the merchant or added for the customer. Match on `amount`, record all three.
- **Statuses:** docs list `pending`, `verification_pending`, `successful`, `failed`,
  `abandoned`, `reversed`. The plugin also handles `cancelled`.
- **Webhooks:** `notify` is `transaction`, `banktransfer`, `wallet_funding`, `payout` or
  `recurringtransaction`; the plugin also answers a `test_assess` ping. Source IP
  `18.233.137.110`. Retried 3 times, 5 seconds apart, so reconciliation polling is mandatory.
- **De-duplication:** key on reference, notify type and status together, so that a later
  reversal is not discarded as a duplicate.
- **Proxies:** trust `X-Forwarded-For` only from our own proxies, reading from the right.

## Proposed status mapping (not implemented)

| Novac | KobIQ |
|---|---|
| `pending`, `verification_pending` | `PENDING` |
| `successful`, with reference, amount and currency matching | `SUCCEEDED` |
| `successful` with a mismatch | `UNKNOWN`, flagged for review |
| `failed` | `FAILED` |
| `cancelled`, `abandoned` | `FAILED`, still re-checked for a late success |
| `reversed` | `REVERSED` |
| timeout, 404, unrecognised value | `UNKNOWN`, then reconcile |

The state machine in Phase 6 must therefore allow `FAILED` to `SUCCEEDED`, but only from a
server-side verification.

## MVP recommendation

Use hosted checkout only. It covers cards, bank transfer and USSD, and keeps card data off
KobIQ servers, so the direct card charge and encryption APIs are not needed. Leave virtual
accounts and payouts until Novac publishes response formats.

## Sandbox check

Get test keys from the dashboard, then run `scripts/novac_probe.py` (instructions at the top
of the file). Record the results here:

1. Does the checkout page show NGN 100.00?
2. What does a second `initiate` with the same reference return?
3. What does verify return before and after payment?
4. Is verify refused with the public key?

[Test cards](https://developer.novacpayment.com/docs/api-basics/testing.md): success
`5555 5555 5555 4444`, `12/30`, CVC `123`, PIN `1234`; failure `1234 5678 9876 5432`,
`12/30`, CVC `455`, PIN `567`; any 6-digit OTP.

## Still to ask Novac

1. Is a repeated `transactionReference` or payout `reference` rejected?
2. Can you sign webhooks? Is the source IP stable?
3. What are all the refund statuses, and is there a refund webhook?
4. What do the virtual account endpoints return?
5. When is settlement, and is there a settlement notification or report?

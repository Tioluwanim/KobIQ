# API

Base path `/api/v1`. Full schemas are in OpenAPI at `/docs`. Errors follow [errors.md](errors.md).

## Auth

| Method and path | Body | Result |
|---|---|---|
| `POST /auth/register` | email, password, first_name, last_name, phone_number | 202, same answer whether or not the email is taken |
| `POST /auth/verify-email` | token, password | 204 |
| `POST /auth/verify-email/resend` | email | 202 |
| `POST /auth/login` | email, password | access and refresh tokens |
| `POST /auth/firebase` | id_token | exchange a verified Firebase ID token for KobIQ tokens |
| `POST /auth/refresh` | refresh_token | a new pair; the old refresh token is spent |
| `POST /auth/logout` | refresh_token | 204, ends that session |
| `POST /auth/logout-all` | (bearer) | 204 |
| `POST /auth/password/forgot` | email | 202 |
| `POST /auth/password/reset` | token, new_password | 204, ends every session |
| `POST /auth/password/change` | (bearer) current_password, new_password | 204, ends other sessions |

Passwords are 10 to 128 characters with no composition rules.

## Profile

`GET /users/me` and `PATCH /users/me` (first_name, last_name, phone_number).

## Staff

| Method and path | Who |
|---|---|
| `GET /admin/users`, `GET /admin/users/{id}` | support (contacts masked), admin |
| `PUT /admin/users/{id}/role` `{role}` | admin |
| `POST /admin/users/{id}/suspend`, `/reactivate` `{reason}` | admin |
| `GET /admin/audit-logs` | admin |

Make the first admin after they register and verify:
`uv run python -m scripts.create_admin you@example.com`

## Finance

All require a signed-in user and only ever touch that user's data. Staff have no access.
Rules are in [financial-engine.md](financial-engine.md).

| Method and path | Purpose |
|---|---|
| `POST`, `GET /finance/records` | Add; list (`?kind=`) |
| `GET`, `PATCH`, `DELETE /finance/records/{id}` | One record |
| `POST /finance/records/{id}/confirm` | Still accurate |
| `POST`, `GET /finance/balance` | Record; latest (`null` if none) |
| `GET`, `PUT /finance/preferences` | Buffer and `declared_none` |
| `GET /finance/summary?month=2026-12` | Totals, available to save, spending by category |
| `GET /finance/upcoming?days=30` | Commitments falling due |
| `POST /finance/affordability` `{amount, purchase_date?}` | Simulation; saves nothing |

## Savings

Signed-in users only, own data only. Rules are in [savings.md](savings.md). Paths are under
`/savings`.

| Method and path | Purpose |
|---|---|
| `POST`, `GET /plans` | Create `{name, target_amount, target_date, planned_amount?, cadence?, start_date?}`; list (`?status=`) |
| `GET`, `PATCH /plans/{id}` | One plan with progress |
| `POST /plans/{id}/pause`, `/resume`, `/complete`, `/cancel` | Change status |
| `POST /plans/{id}/contributions` `{amount, contributed_on?, note?}` | Report one; needs `Idempotency-Key` |
| `GET /plans/{id}/contributions`, `GET /contributions` | History |
| `POST /plans/{id}/contributions/{cid}/void` | Undo a self-report |
| `GET /overview` | Does this month's plan fit? |

## Opportunities

Rules are in [opportunities.md](opportunities.md).

| Method and path | Purpose |
|---|---|
| `GET /opportunities?q=&category=&include_closed=&free_only=` | Search published listings |
| `POST /opportunities` | Submit `{category, title, organiser, description, eligibility, participation_instructions, opens_on?, closes_on?, fee_amount?, financial_requirements?}` |
| `GET /opportunities/{id}` | One published listing |
| `GET /opportunities/mine`, `/mine/{id}` | Your listings and their status |
| `PATCH /opportunities/{id}`, `POST /{id}/withdraw` | Edit (goes back to review) or withdraw |
| `POST /opportunities/{id}/report` `{reason, details?}` | Report |

Administrators only, under `/admin`:

| Method and path | Purpose |
|---|---|
| `GET /opportunities?status=`, `/opportunities/{id}` | Review queue, oldest first |
| `POST /opportunities/{id}/approve` `{version, organiser_verified?, verification_note?}` | Publish |
| `POST /opportunities/{id}/reject` `{version, reason}` | Send back |
| `POST /opportunities/{id}/remove` `{reason}` | Take down |
| `GET /opportunity-reports`, `POST /opportunity-reports/{id}/resolve` `{action, reason}` | `dismiss` or `remove` |

Listing text is user-written. Render it as plain text, never as HTML.

## Payments

Payment order creation and the authoritative amount are server-controlled by the owning domain.
Do not send a transaction price as authoritative client data.

| Method and path | Purpose |
|---|---|
| `GET /payments/{id}` | Read the user's own payment order |
| `POST /payments/{id}/initiate` | Create a Novac hosted checkout; initiation is not payment confirmation |
| `POST /payments/{id}/verify` | Verify by server secret key and confirm only matching NGN reference/amount/currency |
| `POST /webhooks/novac` | Novac notification receiver; source IP-filtered and re-verifies status |
| `GET /activity` | Paginated, user-owned payment, savings and financial activity |

States are `CREATED`, `PENDING`, `SUCCEEDED`, `FAILED`, `UNKNOWN`, `REVERSED`,
`REFUND_PENDING`, and `REFUNDED`. `UNKNOWN` requires reconciliation or manual review.
KobIQ never treats a redirect or webhook as proof of collection.

Airtime, data, electricity and payouts are not publicly enabled. Bill fulfilment requires a
separately confirmed Novac bills contract and operational liquidity.

Virtual-account support is available only when Novac merchant credentials and permissions are
configured:

| Method and path | Purpose |
|---|---|
| `GET /payments/receiving/banks?currency=NGN` | Retrieve Novac-supported settlement banks |
| `POST /payments/receiving/accounts` | Create a Novac `reserved` or `checkout` receiving account |

## Bank connections

| Method and path | Purpose |
|---|---|
| `POST /bank-connections/start` | Record consent and initialize a Mono connection |
| `POST /bank-connections/complete` | Exchange the temporary Mono code and synchronize account data |
| `GET /bank-connections` | List the user's consented connections |
| `POST /bank-connections/{id}/sync` | Page and import Mono transactions |
| `POST /bank-connections/{id}/disconnect` | Revoke local consent and unlink where provider access remains |
| `POST /bank-connections/webhooks/mono` | Verify Mono's webhook secret and process account events |

## Copilot

The Copilot endpoint uses the configured Groq model only for explanation and is not authorized
to move money or mutate financial balances:

| Method and path | Purpose |
|---|---|
| `POST /intelligence/copilot/chat` | Create or continue a persistent conversation |
| `POST /intelligence/copilot/chat/stream` | Stream server-sent Groq answer chunks |
| `GET /intelligence/copilot/conversations` | Read the user's persistent Copilot history |

## For the frontend

- Emails link to `{FRONTEND_BASE_URL}/verify-email#token=...` and `/reset-password#token=...`.
  Read the token from the fragment and POST it. The verify page must ask for the password.
- A login failure can mean the email is unverified, so offer "resend verification" there.
- Firebase: send only the Firebase ID token to `POST /auth/firebase`. Never send it as the
  KobIQ `Authorization` token. Existing email accounts must be linked deliberately; they are
  never taken over silently.
- Hosted checkout: open `redirect_url` for Novac checkout, then call the verify endpoint. Do not
  mark a payment successful on redirect return alone.
- Send one refresh at a time. Reusing a spent refresh token is treated as theft and ends the
  session.
- Tokens travel in JSON and the `Authorization` header, not cookies. Keep them out of
  `localStorage` where possible.

## Example

```bash
B=http://localhost:8000/api/v1
curl -X POST $B/auth/register -H 'Content-Type: application/json' -d '{"email":"ada@example.com",
  "password":"correct-horse-battery","first_name":"Ada","last_name":"Obi",
  "phone_number":"08031234567"}'
# copy the token from the email printed in the server terminal
curl -X POST $B/auth/verify-email -H 'Content-Type: application/json' \
  -d '{"token":"<token>","password":"correct-horse-battery"}'
curl -X POST $B/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"ada@example.com","password":"correct-horse-battery"}'
curl $B/users/me -H 'Authorization: Bearer <access_token>'
curl -X POST $B/savings/plans -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' -d '{"name":"Laptop RAM","target_amount":"40000",
  "target_date":"2027-03-01","planned_amount":"4000","cadence":"weekly"}'
curl -X POST $B/savings/plans/<plan_id>/contributions -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' -H "Idempotency-Key: $(uuidgen)" -d '{"amount":"4000"}'
```

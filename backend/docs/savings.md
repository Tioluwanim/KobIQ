# Savings goals and contributions

A savings plan is a planning and tracking tool. It is **not** a deposit account. KobIQ moves and
holds no money, so there is no balance to withdraw.

## Kinds of money

| Field in `progress` | Meaning | Who can write it |
|---|---|---|
| `planned_amount` (on the plan) | What the student intends to set aside | The student |
| `reported` | What the student says they set aside | The student |
| `payment_confirmed` | Backed by a verified payment | The server only, from Phase 8. Always `0.00` today |
| `held_by_partner` | Held by a licensed savings partner | Nobody. Always `null`: there is no partner |

`total_recorded` is `reported` + `payment_confirmed`. The database refuses a confirmed
contribution that has no payment reference.

## Plans

A plan has a name, target amount and target date. A schedule (`planned_amount` and `cadence`:
`daily`, `weekly`, `monthly`) is optional. Limits: 50 plans, 2000 contributions per plan.

| Status | Can become |
|---|---|
| `ACTIVE` | `PAUSED`, `COMPLETED`, `CANCELLED` |
| `PAUSED` | `ACTIVE`, `COMPLETED`, `CANCELLED` |
| `COMPLETED`, `CANCELLED` | nothing |

- `COMPLETED` needs `total_recorded` to reach the target. It can rest on self-reports, so never
  read it as proof that money exists.
- Repeating a status change is accepted.
- Plans and contributions are never deleted. A mistaken self-report is voided while the plan is
  open; it stays in the history and stops counting.

## Progress

| Field | Meaning |
|---|---|
| `needed_per_week` | What is left, spread over the days to the target date |
| `expected_by_now` | What the schedule called for before today |
| `behind_by` | `expected_by_now` minus `total_recorded`, never below zero |
| `projected_completion` | When the schedule reaches the target if nothing is missed |

Schedule fields are `null` when the plan has no schedule or is not active.

Resuming a plan or changing its schedule restarts the schedule from today: what was recorded
before today becomes the starting point, so paused time is not counted as missed.

## Retries

`POST /savings/plans/{id}/contributions` requires an `Idempotency-Key` header (16 to 64
letters, digits, `-` or `_`). Create one per contribution and send the same one when retrying.

- Same key, same request: the original contribution is returned, not a second one.
- Same key, different request: `409`.

## Overview

`GET /savings/overview` adds up this month's scheduled contributions for active plans that have
not reached their target, and compares them with `available_to_save` from the financial profile.
`plan_fits` is `null` when the profile lacks income, expenses or commitments.

## Limitation

Recording a contribution does not change the balance used by the affordability check. If the
saved money is still in the account that balance came from, the check counts it as spendable.

# Financial profile and calculations

Plain arithmetic on `Decimal` naira. No AI takes part. An AI layer added later may explain
these results, never produce or change them.

## What a student records

| Thing | Notes |
|---|---|
| Records | `income`, `expense` or `commitment`; one-off, daily, weekly, monthly or yearly |
| Balance | Money they say they have on a date. KobIQ holds no money. |
| Preferences | A minimum buffer, and kinds they have none of (`declared_none`) |

Send amounts as strings (`"1500.50"`) or whole numbers. JSON decimals are rejected.

Every record and balance has a `source` and a `verification_status`:

| Status | Meaning |
|---|---|
| `USER_REPORTED` | The student said so |
| `ESTIMATED` | The student is guessing |
| `NEEDS_UPDATE` | A repeating record not confirmed for 90 days |
| `NOVAC_VERIFIED` | Set only by the server from a verified payment (Phase 8). Read-only. |

## Rules

**Missing is not zero.** A total is `null` with basis `unknown` when nothing is recorded for
the period, unless the student declared they have none. One exception: with commitments on
record, a current or future month with nothing due shows zero.

**Totals are of what was recorded**, which may not be everything the student spends.

**Available to save** = income − expenses − commitments for the month, never below zero
(`net` keeps the shortfall). It is `null` if any of the three is unknown.

**Repeating dates** count from the start date. The 31st falls on a short month's last day and
returns to the 31st afterwards.

## Affordability

"If I pay X on day D, how low does my money get in the 30 days after?"

1. Start from the latest balance.
2. Add expected income and take off expenses and commitments, day by day.
3. On the balance date, payments are taken off but income is not added, because the balance
   may already include that income.
4. Estimated and outdated income is ignored. A warning says if it would change the answer.

| Verdict | Lowest balance from D to D+30 |
|---|---|
| `affordable` | at or above the buffer (or zero) |
| `tight` | zero or more, but under the buffer |
| `not_affordable` | below zero |
| `unknown` | `missing` lists what to add |

It is `unknown` without a balance from the last 30 days, a repeating expense (or "I have
none"), and commitments (or "I have none"). A balance over 7 days old adds a warning.

Limitations:
- A one-off commitment dated before the balance is assumed to be paid. If it is overdue and
  unpaid, the answer is too optimistic.
- A commitment paid early is counted again until its record is removed (too cautious).

## Savings progress

Plans report progress with `savings_progress`; see [savings.md](savings.md).

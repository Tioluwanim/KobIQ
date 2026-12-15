# Guardian

## Purpose
Decision support before a user spends money.

## Endpoint
`POST /api/v1/intelligence/guardian/assess`

Request:
```json
{"amount":"5000.00","purchase_date":"2026-12-14","horizon_days":30}
```

## Decision outcomes
- `PROCEED`: affordable and no caution warnings
- `CAUTION`: tight or affordable with warning flags (old/stale/estimated/missing-confidence signals)
- `PROTECT`: projected to go below zero
- `UNKNOWN`: missing key inputs

## Notes
- Uses deterministic affordability engine.
- No money movement.
- Returns reasons, assumptions, warnings, missing info, evidence, and data quality.

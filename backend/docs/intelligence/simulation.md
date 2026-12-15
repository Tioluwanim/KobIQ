# Simulation

## Endpoint
`POST /api/v1/intelligence/simulation/run`

## Supported change types (v1)
- `add_record`
- `remove_matching_records`
- `scale_category_spend`
- `one_off_expense`
- `one_off_income`

## Safety
- Runs on in-memory copies of engine entries.
- Does not write to database.
- Does not initiate payments.
- Unsupported change types are rejected per item.

## Output
- baseline vs simulated monthly projection
- affordability context comparison
- delta fields
- assumptions/uncertainty/evidence

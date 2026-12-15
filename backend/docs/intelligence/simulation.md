# Simulation

## Existing simulation (preserved)

`POST /api/v1/intelligence/simulation/run` applies the existing five scenario types to in-memory
copies of the current financial entries:

- `add_record`
- `remove_matching_records`
- `scale_category_spend`
- `one_off_expense`
- `one_off_income`

The deterministic engine supplies the baseline, scenario and comparison. No source-of-truth
financial row or payment is changed.

## Validation and history

Inputs remain bounded. Scale factors must be finite values from 0 to 10; invalid date ordering and
scenario-incompatible date/factor fields are rejected. The result is persisted in
`intelligence_simulation_runs` with the request, result, engine version and a permanent
`HYPOTHETICAL` status. History and detail routes are scoped to the current user.

No simulation result is merged into observed Twin state or used as an actual transaction. No
additional scenario types have been added.

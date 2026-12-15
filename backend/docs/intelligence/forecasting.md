# Forecasting

## Implemented baseline

`GET /api/v1/intelligence/twin/forecast?horizon_months=3` exposes only a narrow series:
historically confirmed KobIQ payment-order outflows. It is not a forecast of the user's complete
spending, income, bank activity or future balance.

Implemented `Decimal` baselines:

- Naive last observation.
- Rolling median over at most three observations.
- Seasonal naive with a 12-month period only after at least two years of monthly history.

The serving baseline is selected by lowest rolling-origin one-step MAE, with naive as the stable
tie-breaker. Evaluation reports MAE, WAPE, sMAPE and MASE. Fewer than three monthly observations
or a stale pipeline produces `INSUFFICIENT_DATA` and null predictions. No individual model is
trained.

Prediction bounds are left null unless there are at least five rolling-origin residuals. When
shown, they use a simple historical absolute-residual quantile and are explicitly *not* calibrated;
interval coverage is not claimed. A recently completed full internal scan is required, but that
does not make the event series representative of all personal finances.

## Research and model selection

See [model-research.md](./model-research.md). No neural forecasting model is selected or used in
production. Chronos/TimesFM remain possible future challengers only after chronological
evaluation on appropriate, consented data.

# Intelligence API

All endpoints require authentication and operate on the current user only.

## Endpoints
- `GET /api/v1/intelligence/health` - foundation status (no external calls)
- `GET /api/v1/intelligence/sources` - source registry/config metadata
- `GET /api/v1/intelligence/twin` - current deterministic twin snapshot
- `POST /api/v1/intelligence/guardian/assess` - Guardian decision support
- `POST /api/v1/intelligence/simulation/run` - isolated what-if simulation
- `GET /api/v1/intelligence/twin/history` - paginated current-user snapshot history
- `POST /api/v1/intelligence/twin/refresh` - enqueue/reuse a durable current-user refresh job
- `GET /api/v1/intelligence/twin/refresh/{job_id}` - status/result for an owned refresh job
- `GET /api/v1/intelligence/twin/forecast?horizon_months=3` - narrow confirmed-payment outflow
  baseline forecast; insufficient data yields null predictions
- `GET /api/v1/intelligence/guardian/assessments` - paginated owned purchase/event assessments
- `GET /api/v1/intelligence/guardian/assessments/{assessment_id}` - one owned assessment
- `POST /api/v1/intelligence/guardian/events/{event_id}/assess` - assess an owned normalized event
- `POST /api/v1/intelligence/guardian/assessments/{assessment_id}/acknowledge`
- `POST /api/v1/intelligence/guardian/assessments/{assessment_id}/resolve`
- `GET /api/v1/intelligence/simulations` - paginated hypothetical history
- `GET /api/v1/intelligence/simulations/{simulation_id}` - one owned simulation

Opportunity matching is additive at `GET /api/v1/opportunities/recommendations`; it does not
replace existing opportunity search or CRUD.

## Existing related endpoints
- `GET /api/v1/finance/summary`
- `GET /api/v1/finance/upcoming`
- `POST /api/v1/finance/affordability`

## Compatibility

Existing health, sources, twin, Guardian purchase-assessment and simulation contracts remain
unchanged. Purchase assessments are persisted without altering their response body. Forecasts are
only for confirmed KobIQ payment outflows, not general income, bank activity or personal spending.
Opportunity eligibility is always `NEEDS_REVIEW` because current listing requirements are
unstructured.

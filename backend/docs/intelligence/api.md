# Intelligence API (Foundation)

All endpoints require authentication and operate on the current user only.

## Endpoints
- `GET /api/v1/intelligence/health` - foundation status (no external calls)
- `GET /api/v1/intelligence/sources` - source registry/config metadata
- `GET /api/v1/intelligence/twin` - current deterministic twin snapshot
- `POST /api/v1/intelligence/guardian/assess` - Guardian decision support
- `POST /api/v1/intelligence/simulation/run` - isolated what-if simulation

## Existing related endpoints
- `GET /api/v1/finance/summary`
- `GET /api/v1/finance/upcoming`
- `POST /api/v1/finance/affordability`

## Compatibility
These endpoints are additive; existing finance endpoints remain unchanged.

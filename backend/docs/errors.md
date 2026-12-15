# Error conventions

```json
{"error": {"code": "validation_error", "message": "Request validation failed",
           "request_id": "3f0c...", "details": [{"field": "body.email",
           "message": "Field required", "type": "missing"}]}}
```

| Status | Code |
|---|---|
| 400 | `bad_request` |
| 401 | `authentication_failed` |
| 403 | `permission_denied` |
| 404 | `not_found` |
| 405 | `method_not_allowed` |
| 409 | `conflict` |
| 422 | `validation_error` |
| 429 | `rate_limited` (see `Retry-After`) |
| 503 | `service_unavailable` |
| 500 | `internal_error` |

Clients should branch on `code`, not `message`. `details` appears only when useful and never
repeats submitted values. Send `X-Request-ID` (8 to 64 of `A-Z a-z 0-9 . _ -`) to set your own
correlation ID; every response returns one.

Exception: `/health/ready` returns its own check report with status 503.

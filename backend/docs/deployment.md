# Deployment

## Production preparation

- Use PostgreSQL and Redis managed or isolated services.
- Inject secrets through a deployment secret manager.
- Set `ENVIRONMENT=production`, `DEBUG=false` and `DOCS_ENABLED=false`.
- Use HTTPS for `FRONTEND_BASE_URL` and all CORS origins.
- Configure SMTP rather than console email.
- Restrict direct proxy addresses with `FORWARDED_ALLOW_IPS`.
- Configure Novac keys only in test or production environments as appropriate.
- Never commit the service-account JSON or `.env`.

## Startup order

1. Run migrations once per release:
   `alembic upgrade head`
2. Start API instances.
3. Start payment reconciliation workers.
4. Route traffic after `/health/ready` succeeds.

## Docker

`docker compose up --build` provides local PostgreSQL, Redis, migrations and API. The production Docker image should receive secrets by environment variables or mounted runtime secrets.

## Monitoring

Monitor readiness, worker job counts, unknown payments, dead-letter jobs, webhook failures, provider timeouts and payment mismatch events. Never log payloads containing provider keys, card fields or electricity tokens.

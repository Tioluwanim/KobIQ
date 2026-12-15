# Deployment Notes

## Backend
- Set production env vars (no secrets committed). Required: DATABASE_URL, JWT_SECRET, FRONTEND_BASE_URL, CORS_ALLOWED_ORIGINS.
- Configure Novac secrets and webhook allowlist; run webhook + reconciliation worker.
- Configure Firebase service account/credentials for auth token verification.
- Run Alembic migrations before deploy.

## Frontend
- Set `NEXT_PUBLIC_API_BASE_URL` to deployed backend `/api/v1`.
- Set Firebase public config vars.
- Build: `npm run build` (requires installed deps).

## Bank connections (Mono)
- Optional. Keep disabled unless keys/consent flow/ops are ready.
- Store Mono secret/webhook secrets server-side only.

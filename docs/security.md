# Security Notes

- No secrets committed; use env vars/secret manager.
- Auth: backend-issued JWTs; frontend stores session tokens in sessionStorage and refreshes on 401.
- Payments: server-side Novac verification is source of truth; webhooks are verified by source allowlist + payload dedupe and reconciled.
- Bank connections: Mono secrets server-side only; consent required; disconnect revokes local consent state; manual finance remains available.
- Intelligence: provenance/confidence labels preserved; missing data is not treated as zero.
- Do not log secrets, raw provider credentials, or sensitive payloads.

# Authentication

## Email and password

The backend supports registration, email verification, login, access tokens, refresh-token rotation, logout, password reset, password change, suspension and role checks.

One-time tokens are hashed and have purpose-specific expiry. Refresh reuse revokes the session. Account operations lock the user row and record audit events.

## Firebase

`POST /api/v1/auth/firebase` accepts only `{ "id_token": "..." }`.

The backend uses Firebase Admin and verifies the token before session issuance. It requires:

- `email_verified == true`
- issuer `https://securetoken.google.com/{project_id}`
- audience matching the configured project
- a valid, non-revoked token

The Firebase subject is stored in `external_identities` with a provider/subscriber unique constraint. Existing email accounts are not silently taken over. A suspended account cannot receive a session.

Firebase credentials are optional in local development; if missing, Firebase verification fails closed. A live credential probe passed initialization and confirmed that an invalid token is rejected. Firebase tokens are never used as KobIQ access tokens.

# Security design

## In place

- Argon2id password hashes. Refresh, verification and reset tokens are stored only as SHA-256.
- Access tokens last 15 minutes. Role, status and session are read from the database on every
  request, so suspension and logout apply at once.
- Sessions last 30 days at most. Refresh tokens rotate; reuse ends the session.
- An unverified sign-up cannot log in. Signing up again replaces it, and verifying needs both
  the mailbox and the password, so nobody can prepare an account for someone else.
- Changes to passwords, verification and links lock the user row. Lock the user row before
  session rows; the other order can deadlock.
- Admin changes lock actor and target and re-check the actor's authority.
- Redis rate limits, per IP and per account. They fail closed (503) if Redis is down.
- Audit entries commit with the action. A trigger rejects changes to them.

## Rate limits

| Action | Limit |
|---|---|
| Login, per account and IP | 10 per 15 min |
| Login, per account, all IPs | 100 per hour |
| Login, per IP | 100 per 5 min |
| Register, resend, forgot (each), per address and IP | 3 per 15 min |
| Same, per address, all IPs | 20 per hour |
| Verify, per link | 10 per 15 min |
| Password change, per session | 5 per 15 min |

Per-IP limits are generous because many students share one address.

## Before real users

- **Proxy:** set `FORWARDED_ALLOW_IPS` to your proxy's addresses only. Otherwise every user
  appears to share the proxy's IP and one person can exhaust the limits for everyone.
- **Database role:** run the app as a role that does not own the tables, so it cannot disable
  the audit trigger.
- **Email:** configure SMTP and test delivery.
- **Firebase:** set project ID and credentials only in environments that support Firebase login.
- **Novac:** keep public/secret keys server-side and rotate any credential exposed in `.env` or logs.
- **Webhook:** configure provider source IP and trusted proxy addresses exactly.

## Known limits

- Someone using many IP addresses can block an account's login or email quota for up to an hour.
- Someone can repeatedly sign up with an address that is still unverified, which spoils the
  owner's pending link until they sign up again.
- Sign-up timing differs by a few milliseconds between taken and free addresses.
- No two-factor authentication, breached-password check or phone verification yet.

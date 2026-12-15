# KobIQ frontend (foundation)

`npm install`, copy `.env.example` to `.env.local`, then `npm run dev`.

## Firebase
Enable the Google provider, add your domains under Authentication > Settings > Authorised domains, and paste the web config into `.env.local`.
The redirect fallback needs extra hosting setup on non-Firebase domains: https://firebase.google.com/docs/auth/web/redirect-best-practices

## Temporary backend
`cd backend && pip install -r requirements.txt && uvicorn main:app --reload` (API docs at :8000/docs, tests with `pytest`).
In-memory, no rate limits or session expiry, test payments only (no Novac). Google needs `FIREBASE_PROJECT_ID` set. The browser token sits in sessionStorage; replace with the real backend's session method.

## Tests
`npm test` and `npx playwright test`.

## Not done
Token refresh (needs the backend contract), real Terms and Privacy text, real Novac checkout and refunds, verified opportunity data.

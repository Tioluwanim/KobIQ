# KobIQ frontend redesign: start here

1. Read `docs/frontend-implementation-report.md` first. It says what was verified and what was not.
2. Run it: `cd frontend && npm install && npm run dev` (backend on http://localhost:8000 per `frontend/.env.example`).
3. Tests: `npm test` (16 unit/component tests). `npx tsc --noEmit` and `npx next build` also pass.
4. Check the API contract against a local backend: `frontend/scripts/api_contract_check.py` (see its header).
5. Not verified: anything in a real browser (no screenshots, no Playwright run), Mono/Novac/Firebase flows, Copilot (no backend endpoint), notifications (no backend).
6. Backend work still needed for security: HttpOnly cookies + CSRF; see `docs/frontend-security-and-privacy.md`.

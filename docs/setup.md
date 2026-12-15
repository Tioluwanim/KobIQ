# Setup (Local)

## Backend
1. Copy `backend/.env.example` to `backend/.env` and set real values (DB/JWT/Novac/Firebase/Mono as needed).
2. Create venv and install deps (`pip install -e .[dev]`).
3. Run migrations: `alembic upgrade head`
4. Start API: `uvicorn app.main:app --reload`

## Frontend
1. Copy `frontend/.env.example` to `frontend/.env.local` and set `NEXT_PUBLIC_API_BASE_URL` and Firebase values.
2. Install deps: `npm install`
3. Start app: `npm run dev`

## Notes
- Manual finance features should work without Mono configuration.
- Payments require valid Novac credentials and webhook/IP configuration.
- Mono requires server-side keys; never expose Mono secret key in frontend env.

# ResolveIT frontend

ResolveIT is a React 19, TypeScript, Tailwind CSS v4 and TanStack Router service desk UI.

## Run locally

Start the backend first. Copy `backend/.env.example` to `backend/.env.dev`, fill in the
PostgreSQL and JWT settings, then run:

```sh
cd backend
uv sync --extra dev
uv run alembic upgrade head
uv run python -m app.seed
uv run python run_dev.py --host 127.0.0.1 --port 8000
```

Use this entry point on Windows so psycopg uses a compatible selector event loop.
It accepts `--host` and `--port` for local testing.

The seed command creates two users, a senior and a junior agent, and three sample
tickets. Set the four `SEED_*_PASSWORD` values in the ignored `backend/.env.dev`
before seeding; those values are the demo login passwords. The seed is idempotent.

Then start the frontend:

```sh
cd frontend
npm install
npm run dev
```

In development, `/api` requests are proxied to `http://127.0.0.1:8000`. Set
`VITE_API_URL` to the deployed API root (for example
`https://api.example.com/api/v1`) when the API is on another origin. The backend
allows credentials only from the configured `CORS_ORIGINS` and `FRONTEND_URL`.
Sample data is opt-in with `VITE_USE_MOCKS=true`; otherwise API or database errors
are shown instead of being replaced by fake records.

## Build and lint

```sh
npm run build
npm run lint
```

## Screens

- `/` and `/my-dashboard`: team and personal dashboards
- `/issues` and `/my-issues`: issue tables with filters, sorting and pagination
- `/agents`: support team table
- `/files` and `/my-files`: database-backed report preview and CSV download
- `/issues/new` and `/my-issues/new`: issue creation variants
- `/agents/new`: agent creation
- `/login`: user or agent sign-in
- `/agent-signup`: junior agent registration
- `/forgot-password` and `/reset-password`: email-based account recovery

Ticket lists, agent lists, and dashboard charts load from the authenticated database.
The files screen downloads current ticket data as CSV; there is no persistent file
upload endpoint. Password reset email delivery requires valid Resend configuration
in `backend/.env.dev` and a verified sending domain in Resend, with `EMAIL_FROM` set
to an address on that domain. Resend's unverified test mode only permits sending to
the Resend account owner's address.

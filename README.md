# Chunkwise

Upload a PDF, get an MCQ quiz generated from it. v1 is private (owner + about 10 classmates), free tiers only.

## Start here
1. `SETUP.md`: set up the dev machine (Ubuntu; no Docker, on purpose).
2. `plan.md`: scope, decisions, timeline, risks.
3. `CLAUDE.md`: working agreement. Read before coding.
4. `docs/ARCHITECTURE.md`: modules and seams.
5. `.scratch/chunkwise-v1/issues/`: tickets. Start with `01`, then follow the blocking edges.

## Local walking skeleton (ticket 03)

Set `DATABASE_URL` to the Neon `dev` branch's pooled connection string for API
requests, and `DATABASE_URL_UNPOOLED` to that same branch's direct connection
string for Alembic migrations. Keep both in the ignored `backend/.env` file; do
not commit it. The health test uses an in-memory database and does not need Neon.

Apply or roll back the tiny schema-check migration from `backend/`:

```
uv run alembic upgrade head
uv run alembic downgrade base
```

Before starting the API, enable `vector` in both Neon `dev` and `test` branches
from each branch's SQL editor with `CREATE EXTENSION IF NOT EXISTS vector;`.

Start the backend in one terminal:

```
cd backend
uv sync --extra dev
uv run uvicorn app.main:app --reload
```

Then start the page in another terminal:

```
cd frontend
npm install
npm run dev
```

Open the Vite URL (`http://127.0.0.1:5173`). The page calls
`http://127.0.0.1:8000/health`; both rows show `ok` when the API and its Neon
database connection are available.

## Deploy (ticket 04)

Secrets go only in the Render dashboard, never in git. Production uses the Neon default
branch (not `dev` or `test`).

1. Neon, once, from the default branch's SQL editor: `CREATE EXTENSION IF NOT EXISTS vector;`
   Then from `backend/`, with `DATABASE_URL_UNPOOLED` exported to the default branch's direct
   string: `uv run alembic upgrade head`.
2. Render -> New -> Web Service, connect this repo. Root directory `backend`, runtime Python,
   build `pip install .`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`,
   health check path `/health`. Environment: `PYTHON_VERSION=3.12.x`, `DATABASE_URL` (pooled
   string of the default branch), `FRONTEND_ORIGIN` (set after step 3).
3. Render -> New -> Static Site, same repo. Root directory `frontend`, build
   `npm install && npm run build`, publish directory `dist`. Environment: `VITE_API_URL`
   (the API's `https://...onrender.com` address, no trailing slash). Copy the site's address
   into the API's `FRONTEND_ORIGIN` and redeploy the API.
4. Open `<api>/health`, then the static site. Both rows should show `ok`.

## Accounts (ticket 06)

Students sign up with an invite code. The API needs `JWT_SECRET` (a long random string) in
`backend/.env` locally and in the Render dashboard for production. Generate one with:

```
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Create the `users` and `invite_codes` tables with `uv run alembic upgrade head` (from `backend/`,
with `DATABASE_URL_UNPOOLED` pointing at the target branch). Then, with `DATABASE_URL` pointing at
the same branch, create and check invite codes:

```
uv run python -m app.accounts.cli create-invite --uses 10
uv run python -m app.accounts.cli list-invites
```

`GET /me` is the first protected route: it returns 401 without a valid token.

## Quality commands

```
cd backend
uv run pytest
uv run ruff check .
```

Without uv, use the venv + pip path in `SETUP.md` (section 8, Path B).

## Quality tooling (ticket 02)
```
uv tool install pre-commit
pre-commit install
```
This runs ruff (lint + format) and a few hygiene checks on every `git commit`, and a matching
GitHub Actions workflow (`.github/workflows/ci.yml`) re-runs lint + test on every push and pull
request.

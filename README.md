# Chunkwise

Upload a PDF, get an MCQ quiz generated from it. v1 is private (owner + about 10 classmates), free tiers only.

## Start here
1. `SETUP.md`: set up the dev machine (no Homebrew, no Docker, on purpose).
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

## Quality commands

```
cd backend
uv run pytest
uv run ruff check .
```

On macOS 12 use the venv + pip path in `SETUP.md` instead of uv.

## Quality tooling (ticket 02)
```
uv tool install pre-commit
pre-commit install
```
This runs ruff (lint + format) and a few hygiene checks on every `git commit`, and a matching
GitHub Actions workflow (`.github/workflows/ci.yml`) re-runs lint + test on every push and pull
request.

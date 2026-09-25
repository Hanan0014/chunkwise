# Chunkwise

Upload a PDF, get an MCQ quiz generated from it. v1 is private (owner + about 10 classmates), free tiers only.

## Start here
1. `SETUP.md`: set up the dev machine (no Homebrew, no Docker, on purpose).
2. `plan.md`: scope, decisions, timeline, risks.
3. `CLAUDE.md`: working agreement. Read before coding.
4. `docs/ARCHITECTURE.md`: modules and seams.
5. `.scratch/chunkwise-v1/issues/`: tickets. Start with `01`, then follow the blocking edges.

## Commands (available after ticket 03)
```
cd backend
uv sync --extra dev
uv run pytest
uv run ruff check .
uv run uvicorn app.main:app --reload

cd frontend
npm install
npm run dev
```
On macOS 12 use the venv + pip path in `SETUP.md` instead of uv.

## Quality tooling (ticket 02)
```
uv tool install pre-commit
pre-commit install
```
This runs ruff (lint + format) and a few hygiene checks on every `git commit`, and a matching
GitHub Actions workflow (`.github/workflows/ci.yml`) re-runs lint + test on every push and pull
request — a skeleton for you to fill in as part of ticket 02.

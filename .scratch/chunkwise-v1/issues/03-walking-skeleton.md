# 03 · Walking skeleton

Status: ready-for-agent
Owner: Agent
Estimate: about 4 hours

## What to build
A thin path through every layer: a React page calls the API, the API checks the database, and the page shows 'API ok / DB ok'. Test and lint commands work. Nothing else.

## Steps
1. Agent states assumptions and a step -> verify plan before coding -> verify: you approve or adjust it
2. Backend wiring: settings from environment and one health endpoint that also checks the database -> verify: an automated test calls it
3. Database session and migration tooling; apply one trivial migration to the Neon dev branch -> verify: the migration applies and rolls back cleanly and the vector extension is present
4. Frontend scaffold with Tailwind and one page that calls the API -> verify: the page shows the status when run locally
5. Let the frontend origin call the API and document run and test commands in the README -> verify: someone could follow the README from a clean clone

## Acceptance criteria
- [ ] Health test passes
- [ ] Page shows API ok and DB ok locally
- [ ] Vector extension enabled on dev and test branches
- [ ] No secrets committed
- [ ] The diff contains nothing beyond this ticket

## Blocked by
- 02 · Repo skeleton and conventions

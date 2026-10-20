# 04 · Deploy the skeleton

Status: complete
Owner: Agent
Estimate: about 3 hours

## What to build
The same skeleton live on the internet: API on Render free, database on Neon, frontend as a static site. This proves the free stack works before features depend on it.

## Steps
1. Connect the repo to Render and set environment variables in the dashboard, not in git -> verify: the build succeeds [x]
2. Deploy the API -> verify: the public health address answers OK, including after a cold start [x]
3. Deploy the frontend pointing at the API -> verify: the public page shows API ok and DB ok [x]
4. Measure the cold-start time and add a short 'first load can take a minute' note to the page -> verify: the measured time is written in the plan's risks table [x]

## Acceptance criteria
- [x] Public page works from another device (a phone)
- [x] Secrets exist only in dashboards
- [x] Cold-start time recorded
- [x] Deploy steps written in the README

## Blocked by
- 03 · Walking skeleton

## Verification notes
- API: https://chunkwise-api.onrender.com (Render free web service, Python 3.12). Render build log ended "Build successful"; `/health` returns `{"api":"ok","database":"ok"}`.
- Frontend: https://chunkwise-51xy.onrender.com (Render static site). CORS check: the API returns `access-control-allow-origin` for exactly this origin.
- Phone: owner opened the static site on 4G (Wi-Fi off) and saw API ok and Database ok (2026-10-19).
- Secrets: `DATABASE_URL`, `VITE_API_URL` and `FRONTEND_ORIGIN` are set only in the Render dashboard. A search of all git history for connection strings and Neon/Groq key patterns found only the placeholders in `backend/.env.example`.
- Cold start: after an overnight idle, the first `/health` took 38.8 s (status 200); the next took 0.85 s (2026-10-20). Recorded in the plan's risks table. The page shows the "first load can take a minute" note.
- Deploy steps: README "Deploy (ticket 04)"; deploy config decision in the plan's decisions log.

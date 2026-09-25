# 04 · Deploy the skeleton

Status: ready-for-agent
Owner: Agent
Estimate: about 3 hours

## What to build
The same skeleton live on the internet: API on Render free, database on Neon, frontend as a static site. This proves the free stack works before features depend on it.

## Steps
1. Connect the repo to Render and set environment variables in the dashboard, not in git -> verify: the build succeeds
2. Deploy the API -> verify: the public health address answers OK, including after a cold start
3. Deploy the frontend pointing at the API -> verify: the public page shows API ok and DB ok
4. Measure the cold-start time and add a short 'first load can take a minute' note to the page -> verify: the measured time is written in the plan's risks table

## Acceptance criteria
- [ ] Public page works from another device (a phone)
- [ ] Secrets exist only in dashboards
- [ ] Cold-start time recorded
- [ ] Deploy steps written in the README

## Blocked by
- 03 · Walking skeleton

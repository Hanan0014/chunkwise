# 06 · Invite-code signup and login

Status: complete
Owner: Agent
Estimate: about 5 hours

## What to build
A student signs up with an invite code, logs in and stays logged in, and every non-public endpoint rejects anonymous calls. Built as the accounts module from ARCHITECTURE.md: a small interface (sign up, log in, identify the caller) with hashing and tokens hidden inside.

## Steps
1. Agent states assumptions and a step -> verify plan -> verify: you approve or adjust it [x]
2. Write tests through the accounts interface first: bad code, used-up code, duplicate email, wrong password, expired token -> verify: the tests fail for the right reasons [x]
3. Implement until the tests pass -> verify: all green [x]
4. Add sign-up, login and logout screens and protect the API routes -> verify: manual run: a valid code signs up, an invalid code shows a clear message, an anonymous call is rejected [x]
5. Give the owner a simple way to create invite codes with a use limit -> verify: create a code, use it, exhaust it [x]

## Acceptance criteria
- [x] Passwords are stored hashed
- [x] Tokens expire
- [x] Invite codes have use limits
- [x] No password or token appears in logs
- [x] Tests cover the five cases above

## Blocked by
- 03 · Walking skeleton

## Verification notes (2026-10-21)
- Plan approved by the owner; decisions recorded in the plan's decisions log (Argon2id at OWASP's minimum profile, JWT HS256 with 7-day expiry, Bearer token in `localStorage`, atomic invite-code use, owner CLI).
- Tests first: they failed on the missing module, then passed. `uv run pytest` -> 15 passed: bad code, used-up code, duplicate email (does not consume a use), wrong password, unknown email (same error), expired token (clock injected via `log_in(now=...)`), tampered token, short password, password stored as `$argon2id$`, happy path; HTTP: anonymous and bad-token `/me` rejected with 401, signup then `/me`, clear bad-code message, no password or token in logs. The logs test was checked by temporarily adding a log line with the password: it failed, then passed once removed.
- Migration `0002_accounts` upgrades and downgrades cleanly (SQLite); applied to the Neon production branch (`0002_accounts` head), with `vector` 0.8.6 enabled there.
- Real Postgres: the accounts flow was run against production inside a rolled-back transaction (happy path, used-up code, duplicate email, wrong password, expired token, Argon2id hash); nothing remained afterwards.
- Owner CLI: a 2-use code allowed two sign-ups and refused the third; `--uses 0` is rejected. First real code created with 11 uses.
- Live (https://chunkwise-api.onrender.com, after deploy): anonymous `/me` 401; bad code 400 with a clear message; valid sign-up 201 with a token (so `JWT_SECRET` is set on Render); `/me` 200; used-up code 400; wrong password 401; correct login 200; CORS preflight allowed for the static site. The temporary test user and code were deleted.
- Server logs show only method, path and status: no password or token.
- Owner browser test: signed up with the real invite code, stayed signed in, logged out and back in.
- Found during the run: PR #1 had merged the T05 spike into `main`, exposing `/spike/*` publicly; reverted (`d0c72eb`) before T06 was deployed.
- Known gap: no "forgot password". The owner resets a password manually (README snippet pending); recorded in the plan's open items.


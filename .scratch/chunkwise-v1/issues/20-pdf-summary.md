# 20 · Summarise a PDF; remove search

Status: complete, awaiting owner review
Owner: Agent (the owner asked the agent to build it; the owner reviews)
Estimate: about 4 hours

## What to build
Beside "Quiz me" on each ready PDF, a "Summarise" button shows the PDF's main sections: 4 to 8 headed sections, each with 2 to 4 key points and the slide pages they came from. It is made once, saved with the PDF and shown instantly after that. The per-PDF search (a debug view from T09) is removed from the app and the API; retrieval's `search` stays for the eval harness. Requested by the owner, 2026-10-31.

## Steps
1. Log the decision (scope, cost, shape) -> verify: the row is in the decisions log before code
2. Remove the search icon, `DocumentSearch.tsx`, `GET /documents/{id}/search` and its HTTP test -> verify: the route answers 404; the build passes
3. Summary module: split pages into parts under the per-minute token limit, summarise each, merge when there is more than one, keep only pages that exist, save -> verify: unit tests with the fake LLM (short PDF one call, long PDF parts plus merge, bad pages dropped, malformed reply retried, saved summary reused with no call)
4. Summary tokens count toward the class's daily token budget -> verify: a limits test
5. `POST /documents/{id}/summary` and the button and panel -> verify: HTTP tests; a real summary of the largest dev PDF read by eye

## Acceptance criteria
- [x] Search is gone from the app and the API
- [x] "Summarise" sits beside "Quiz me" on every ready PDF
- [x] A summary lists 4 to 8 main sections with key points and real page numbers
- [x] The second request returns the saved summary without calling the LLM
- [x] No call exceeds the per-minute token limit; summary tokens count toward the class budget
- [x] Only the owner can summarise their PDF; the summary is deleted with the PDF

## Blocked by
- 19 · UI redesign (the card layout)

## Verification (2026-10-31)
- Decision logged first ("PDF summaries; search removed (T20)"). Search: route, `ChunkResponse`, `DocumentSearch.tsx`, the icon and its styles removed; `GET /documents/{id}/search` now 404 (tested). `retrieval.search` kept for the eval harness.
- Tests written first, then the code: 11 unit tests (one call for a short PDF; 30 pages of 300 words split into parts under the word limit, every page read once, then merged; invented pages dropped; malformed and BadOutput replies asked again; failure message after the tries, nothing saved; rate limit waited out; saved summary reused with no LLM call; owner only; not ready refused; deleted with the PDF; tokens count toward the class budget, not the quiz allowance) and 3 HTTP tests. 122 tests pass; ruff clean.
- Migration 0012_summaries on Neon dev: upgrade, downgrade, upgrade.
- Real Groq run on the largest dev PDF (10-Evaluation, 89 pages, about 7,100 words): 50 s, 4 calls, 12,720 + 1,891 tokens (two waits for the per-minute limit), 5 accurate sections with real pages. Reopening is instant.
- Screens checked in headless Chrome: desktop light and 375 px dark; buttons "Quiz me" and "Summarise" side by side, summary opens below them, no horizontal scroll.

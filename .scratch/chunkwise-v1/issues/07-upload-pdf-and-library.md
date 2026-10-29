# 07 · Upload PDF, per-page text, library

Status: ready-for-human
Owner: You (parsing) + Agent (UI)
Estimate: about 6 hours

## What to build
A signed-in student uploads a PDF and sees it in their library with page count and status. Only text-based PDFs up to 150 pages (raised from 20, see decisions log) and 10 MB are accepted; scanned or oversized files are rejected with a clear message. Each student sees only their own documents.

## Steps
1. Collect 3 real PDFs: text-heavy notes, a slide deck exported to PDF, and one with tables or code -> verify: they sit in the private golden folder and are not in git
2. Try the default parsing library on all three and compare extracted text to the pages by eye -> verify: the decision and evidence are in the decisions log
3. Extract text per page and detect pages with no extractable text -> verify: tests use the three PDFs plus a scanned sample and a 21-page sample
4. Store documents and pages per owner -> verify: a test proves user A cannot read user B's document
5. Upload endpoint and library screen (agent) -> verify: a manual upload appears in the library
6. Enforce size and page limits with friendly messages -> verify: both rejections are seen in the UI

## Acceptance criteria
- [x] Only the owner can see a document
- [x] Scanned, oversized and over-long files are rejected with clear messages
- [x] Text per page matches the source on the three PDFs
- [x] Parser choice recorded with evidence

## Blocked by
- 06 · Invite-code signup and login

## Verification (2026-10-29)
- Golden PDFs (git-ignored, `backend/evals/golden/`): `is2205-questions.pdf` (text notes), `is2205-companion.pdf` (code names + diagram), `10-Evaluation.pdf` (slide deck), plus `L9 -Usability Heuristics.pdf` (7 of 54 pages picture-only). Scanned, 151-page and 11 MB samples are generated in tests by `build_pdf` in `tests/conftest.py`.
- `uv run pytest`: 30 passed (golden tests skip where the PDFs are missing, e.g. CI). Owner-only access: `test_only_the_owner_can_see_a_document` and `test_uploaded_pdf_appears_in_the_owners_library_only`.
- All 11 HCI decks (46-127 pages) are accepted by `ingest.add_document`.
- Manual run in a browser (local API on a throwaway SQLite database): `10-Evaluation.pdf` appeared as "89 pages · uploaded"; scanned, 151-page and 11 MB files each showed their message and were not added.
- Migration `0003_documents`: upgrade, downgrade, upgrade checked on SQLite; Postgres SQL reviewed with `--sql`. Applied to Neon `dev` (was empty, now at head). On dev, `10-Evaluation.pdf` uploaded over HTTP in 5.6 s (89 pages, page 20 text correct); a second user's library was empty. Still to do: migrate production before deploying.

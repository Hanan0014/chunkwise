# 07 · Upload PDF, per-page text, library

Status: ready-for-human
Owner: You (parsing) + Agent (UI)
Estimate: about 6 hours

## What to build
A signed-in student uploads a PDF and sees it in their library with page count and status. Only text-based PDFs up to 20 pages and 10 MB are accepted; scanned or oversized files are rejected with a clear message. Each student sees only their own documents.

## Steps
1. Collect 3 real PDFs: text-heavy notes, a slide deck exported to PDF, and one with tables or code -> verify: they sit in the private golden folder and are not in git
2. Try the default parsing library on all three and compare extracted text to the pages by eye -> verify: the decision and evidence are in the decisions log
3. Extract text per page and detect pages with no extractable text -> verify: tests use the three PDFs plus a scanned sample and a 21-page sample
4. Store documents and pages per owner -> verify: a test proves user A cannot read user B's document
5. Upload endpoint and library screen (agent) -> verify: a manual upload appears in the library
6. Enforce size and page limits with friendly messages -> verify: both rejections are seen in the UI

## Acceptance criteria
- [ ] Only the owner can see a document
- [ ] Scanned, oversized and over-long files are rejected with clear messages
- [ ] Text per page matches the source on the three PDFs
- [ ] Parser choice recorded with evidence

## Blocked by
- 06 · Invite-code signup and login

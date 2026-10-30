# 09 · Retrieve: top-k chunks with page numbers

Status: ready-for-human
Owner: You
Estimate: about 5 hours

## What to build
Given a document and a query, return the best chunks with their page numbers. Includes a small debug view and a measured hit rate on hand-written question-to-page pairs. This is the retrieval module from ARCHITECTURE.md.

## Steps
1. Write 20 question -> expected page pairs across the three test PDFs -> verify: the pairs are reviewed
2. Define the retrieval interface (document, query, how many -> chunks with pages) and write tests with the fake embedder for ordering and ownership -> verify: the tests pass
3. Implement with vector similarity search -> verify: results come back ordered by similarity
4. Measure how often the expected page appears in the top 5 -> verify: the number is recorded
5. Try two chunk-size settings, keep the better, and log the decision -> verify: numbers for both are compared
6. Add a simple debug view showing chunk text and page for any query -> verify: you can inspect results for any question

## Acceptance criteria
- [x] Hit rate in the top 5 is measured and recorded (initial target 80%, adjust with evidence)
- [x] Only the owner's documents are searchable
- [x] Chunk-size decision logged

## Blocked by
- 08 · Ingest: chunk, embed, store

## Verification (2026-10-29)
- 20 question -> page pairs: `backend/evals/retrieval_questions.json` over `10-Evaluation` (7), `07- PACT…` (7) and `L9` (6). Written by the agent after reading the slides; **waiting for the owner's review** (step 1).
- Hit rate (`evals/retrieval_hit_rate.py`, real model, Postgres search, throwaway schema): 200/40 words = 20/20 (100%), 100/20 = 19/20 (95%; miss: SUS odd-item scoring, p81). Expected page ranked first: 12/20 vs 13/20. Kept 200/40 (decisions log).
- Search design changed during the ticket: ranking in Python needed every vector of the document (93 vectors = 440 KB) and took 4-25 s from the laptop; ranking in Postgres takes 0.5-1.4 s per search from the laptop. HNSW index dropped (migration 0005) so per-document search is exact.
- Tests: 36 pass on SQLite; the 5 retrieval/search tests need pgvector and run on Postgres when `TEST_DATABASE_URL` is set (all 5 pass), otherwise skip (CI for now). Owner-only: `test_only_the_owner_can_search_a_document`, and the HTTP test gets 404 for another user and 401 when logged out.
- Debug view: each ready document in the library has a Search box showing page, score and chunk text; "roach motel" on `10-Evaluation.pdf` returned page 87 first.
- Incident: the first Postgres test run used a `search_path` connection option, which Neon ignores, so test rows (3 users, 2 documents, 2 invite codes) went into the dev tables. They were deleted by id the same day, and the fixture now names the schema in every statement (`schema_translate_map`); a rerun left dev's counts unchanged.

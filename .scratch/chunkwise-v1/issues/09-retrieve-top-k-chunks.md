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
- [ ] Hit rate in the top 5 is measured and recorded (initial target 80%, adjust with evidence)
- [ ] Only the owner's documents are searchable
- [ ] Chunk-size decision logged

## Blocked by
- 08 · Ingest: chunk, embed, store

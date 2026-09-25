# 08 · Ingest: chunk, embed, store

Status: ready-for-human
Owner: You
Estimate: about 8 hours

## What to build
After upload, background processing (inside the API process) splits pages into chunks that remember their page, embeds them and stores the vectors. The library shows status: queued, processing, ready or failed. This is the ingest module from ARCHITECTURE.md, using the embedder seam.

## Steps
1. Define the ingest interface (start ingesting a document, read its status) and write tests with the fake embedder -> verify: the tests describe the behaviour: chunks keep page numbers, re-running is safe, failure ends in a failed status with a reason
2. Build page-aware chunking with size and overlap as parameters for now -> verify: no chunk exceeds the size limit and every chunk knows its page
3. Connect the real embedder chosen in the spike and store vectors with an index -> verify: a 20-page PDF ingests on the deployed stack; time is recorded
4. Keep job status in Postgres and mark stale 'processing' jobs as failed on restart -> verify: kill the server mid-ingest, restart, and the status is not stuck
5. Show status in the library screen -> verify: queued, processing and ready are visible in order

## Acceptance criteria
- [ ] Ingestion is idempotent
- [ ] Failures are visible with a reason
- [ ] Vector size matches the spike's decision
- [ ] Ingest time for a 20-page PDF is measured and recorded (initial target: under about 30 seconds)

## Blocked by
- 05 · Spike: embedding runtime
- 07 · Upload PDF, per-page text, library

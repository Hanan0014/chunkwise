# 08 · Ingest: chunk, embed, store

Status: complete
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
- [x] Ingestion is idempotent
- [x] Failures are visible with a reason
- [x] Vector size matches the spike's decision
- [x] Ingest time for a 20-page PDF is measured and recorded (initial target: under about 30 seconds)

## Blocked by
- 05 · Spike: embedding runtime
- 07 · Upload PDF, per-page text, library

## Verification (2026-10-29)
- `uv run pytest`: 36 passed. Behaviour tests in `tests/unit/test_ingest_processing.py` (fake embedder): chunks stay on their page and within 200 words, re-running does not duplicate chunks, a failure ends `failed` with a reason and no chunks, a restart fails queued and processing jobs. Every test runs on in-memory SQLite; none can reach Neon.
- Migration `0004_chunks` on Neon `dev`: upgrade, downgrade, upgrade. `vector` extension enabled; HNSW cosine index on `chunks.embedding`; `vector_dims` = 384.
- Laptop + Neon `dev`, real model (bge-small via fastembed, 1 thread): 20-page excerpt of `10-Evaluation.pdf` ready in 8.3 s from upload (20 chunks); full 89-page deck ready in 22.3 s (93 chunks), queued -> processing -> ready seen in order.
- Restart: killed the server (`kill -9`) while a 127-page deck was processing; after restart it showed `failed: The server restarted before this PDF was processed. Please upload it again.`
- Library screen in a browser: the 127-page deck showed queued, then processing, then ready without a reload; failed documents show their reason.
- Render + Neon production (after migration `0004` and deploy `0dac19a`): `02 - HCI Pradigms.pdf`, 46 pages, went queued -> processing -> ready in about 30 s (timed by the owner by eye; the first upload after the deploy, so it likely includes the model download). A 20-page PDF has fewer than half the chunks, so it is under the 30 s target; not timed separately.
- Found: on the laptop the model download from Hugging Face stalled at 0 bytes (slow network); the job stayed `processing` until the server restarted. Worked around locally by copying the T05 model cache to `/tmp/fastembed_cache`. Recorded as a risk in the plan.

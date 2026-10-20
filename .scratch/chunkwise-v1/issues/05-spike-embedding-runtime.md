# 05 · Spike: embedding runtime

Status: complete
Owner: You (done by the agent at the owner's request, 2026-10-20)
Estimate: about 3 hours

## What to build
Decide how text embeddings run, with evidence from the two machines that matter. The dev laptop runs Ubuntu 24.04 on x86_64 (15 GB RAM), where current PyTorch builds exist; the tighter constraint is Render's free instance, which has little RAM. (Originally written for a borrowed Intel Mac.) Options: the full library in-process, a lighter runtime, or hosted inference. Time-box: 3 hours. A documented 'no' is a valid result.

## Steps
1. Pick 2 small candidate models (384-dimension class) and 20 sample chunks from a real PDF -> verify: the list is written down
2. Try the first option on the dev laptop -> verify: 20 chunks embed and time and peak memory are recorded, or the exact reason it failed is recorded
3. Try the same on Render free -> verify: the service stays up and time and memory are recorded
4. If neither fits, try one hosted free option -> verify: latency and limits are recorded
5. Decide and record in the decisions log: model, vector size, where it runs in production and in development, and how the fake embedder in tests behaves -> verify: the decision was checked against what the ingest ticket needs

## Acceptance criteria
- [x] Decision logged with numbers
- [x] Vector size fixed for the ingest ticket: 384
- [x] Development and production behaviour match closely enough, or the difference is written down (same library and model; only speed differs)
- [x] Python is still 3.12

## Blocked by
- 04 · Deploy the skeleton (complete)

## Decision criteria (proposed: adjust before measuring, then don't move them)
- Peak memory on Render free (API + embedder) stays under about 400 MB, leaving headroom below 512 MB
- 20 chunks embed in under about 10 s on Render (upload to quiz must stay under about 60 s for a 20-page PDF)
- Cold start: record how much the model adds to the 38.8 s measured in T04
- Installs cleanly on Python 3.12
- Quality sanity check: for most test questions, the expected chunk ranks first

## Checklist
Work on branch `t05-embedding-spike`. Spike code is throwaway: it never merges to `main`.

**1. Criteria (about 15 min)**
- [x] Read and adjust the decision criteria above
- [x] List the options to try: B (ONNX runtime, e.g. fastembed), A (sentence-transformers / PyTorch), C (hosted) only if A and B both fail
- [x] List 2 candidate models (e.g. `all-MiniLM-L6-v2`, `bge-small-en-v1.5`); note each model card's licence, max input tokens and any query/passage prefix

**2. Inputs (about 15 min)**
- [x] 20 chunks from a real lecture PDF, saved in a git-ignored place
- [x] 3 to 5 test questions, each with the chunk that should answer it
- [x] `git status` shows no PDF or chunk text

**3. Laptop measurements (about 45 min)**
- [x] Option B, model 1: install size, load time, time for 20 chunks, peak memory (`/usr/bin/time -v`), test-question ranking
- [x] Option B, model 2: same numbers
- [x] Option A, better model: same numbers, for comparison
- [x] Note which option and model look best for Render

**4. Render measurements (about 60 min)**
- [x] Temporary endpoint that embeds the 20 chunks and returns time and peak memory
- [x] Deploy it (point the Render API at this branch temporarily, or deploy briefly and remove)
- [x] Record time, peak memory and the Render metrics graph; record an out-of-memory kill if it happens (time and memory from the endpoint; Render metrics graph not captured; no out-of-memory kill)
- [x] Record the extra cold-start time and how the model files reach Render (build time or first use)
- [x] Remove the endpoint and point Render back at `main`; confirm `/health` is ok (2026-10-20: `/spike/memory` returns 404, `/health` ok)

**5. Hosted fallback (only if A and B both fail)**
- [x] One hosted free option: latency for 20 chunks, rate limits, privacy note (lecture text leaves the system)

**6. Decide and record (about 15 min)**
- [x] Decisions log entry: model, vector size, runtime, where it runs in dev and prod, how model files reach Render
- [x] Max input tokens recorded as the upper limit for T08 chunk size
- [x] Fake embedder behaviour written down: deterministic, same vector size, no download
- [x] Dev/prod gap written down, or "none"
- [x] Numbers filled in below; acceptance criteria ticked

## Results
Inputs: 20 page-aware chunks (about 110 words each) from two text-based IS2205 PDFs, and 6 student-style questions, each with the chunk that should answer it. Ranking = expected chunk top-1 / in top-3 / right page top-1. Peak memory is the process's VmHWM. Spike code: branch `t05-embedding-spike` (`spikes/embedding/`, `backend/app/web/spike.py`); never merged.

| Option | Model | Where | Install size | Load time | 20 chunks | Peak memory | Ranking | Notes |
|---|---|---|---|---|---|---|---|---|
| B fastembed (ONNX) | all-MiniLM-L6-v2 | Laptop | 178 MB | 0.55 s | 0.55 s | 353 MB (batch 20) | 3/6, 3/6, 4/6 | |
| B fastembed (ONNX) | bge-small-en-v1.5 | Laptop | 178 MB | 0.6 s | 0.62 s (batch 1) | 272 MB (batch 1), 363 MB (batch 20) | 3/6, 5/6, 5/6 | Batch size is the memory lever; threads are not |
| A sentence-transformers (PyTorch CPU) | bge-small-en-v1.5 | Laptop | 1.1 GB | 13.1 s | 0.9 s | 750 MB | 3/6, 5/6, 5/6 | Over Render's 512 MB: rejected |
| B fastembed, default threads | bge-small-en-v1.5 | Render | build ok | 0 (already loaded) | 79 s | 343 MB | n/a | Render reports 8 CPUs but allows a fraction: threads fight |
| B fastembed, 1 thread | bge-small-en-v1.5 | Render | build ok | 8.0 s (download + load) | 14.5 s | 343 MB (API baseline 92 MB) | n/a | Chosen |
| B fastembed, 1 thread | all-MiniLM-L6-v2 | Render | build ok | 9.6 s | 6.6 s | ~340 MB alone (477 MB with both models loaded) | n/a | |
| C Voyage API | voyage-4-lite, 512 dims | Laptop -> Voyage | none | none | 1.6 s | 42 MB | 4/6, 6/6, 5/6 | No card: 3 requests/min and 10K tokens/min (HTTP 429 after 3) |

## Decision (2026-10-20)
- Model: `BAAI/bge-small-en-v1.5` (MIT licence), 384 dimensions, max input 512 tokens (longer text is truncated). Max input tokens is the upper limit for T08 chunk size. No query prefix (tested without one).
- Runtime: fastembed (ONNX) in the API process, `threads=1`, `batch_size=1`, in development and production.
- Model files reach Render on first use (downloaded from Hugging Face, about 8-10 s download + load). Render's disk is wiped on restart, so this repeats after each cold start; load lazily on first embed so `/health` cold start (38.8 s) is not affected.
- Criteria: memory, Python 3.12 and quality met. Speed criterion (20 chunks under 10 s) missed: 14.5 s, so about 30-45 s for a 20-page PDF. Accepted by the owner because bge retrieves better than MiniLM (top-3 5/6 vs 3/6), stays $0 with no rate limits, keeps lecture text in our system and matches the Hugging Face learning goal. T10 measures the full upload-to-quiz time; fallbacks are MiniLM (same 384 size) or Voyage.
- Dev/prod gap: none in the vectors (same library and model); production is about 20x slower per chunk.
- Fake embedder (tests): deterministic (same text gives the same vector, e.g. derived from a hash of the text), 384 dimensions, unit length, no download or network.
- Finding for T07: most of the owner's lecture PDFs are scans with no extractable text (e.g. 15 pages, 12 characters), which v1 rejects.

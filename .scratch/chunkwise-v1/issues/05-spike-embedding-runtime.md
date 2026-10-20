# 05 · Spike: embedding runtime

Status: ready-for-human
Owner: You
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
- [ ] Decision logged with numbers
- [ ] Vector size fixed for the ingest ticket
- [ ] Development and production behaviour match closely enough, or the difference is written down
- [ ] Python is still 3.12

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
- [ ] Read and adjust the decision criteria above
- [ ] List the options to try: B (ONNX runtime, e.g. fastembed), A (sentence-transformers / PyTorch), C (hosted) only if A and B both fail
- [ ] List 2 candidate models (e.g. `all-MiniLM-L6-v2`, `bge-small-en-v1.5`); note each model card's licence, max input tokens and any query/passage prefix

**2. Inputs (about 15 min)**
- [ ] 20 chunks from a real lecture PDF, saved in a git-ignored place
- [ ] 3 to 5 test questions, each with the chunk that should answer it
- [ ] `git status` shows no PDF or chunk text

**3. Laptop measurements (about 45 min)**
- [ ] Option B, model 1: install size, load time, time for 20 chunks, peak memory (`/usr/bin/time -v`), test-question ranking
- [ ] Option B, model 2: same numbers
- [ ] Option A, better model: same numbers, for comparison
- [ ] Note which option and model look best for Render

**4. Render measurements (about 60 min)**
- [ ] Temporary endpoint that embeds the 20 chunks and returns time and peak memory
- [ ] Deploy it (point the Render API at this branch temporarily, or deploy briefly and remove)
- [ ] Record time, peak memory and the Render metrics graph; record an out-of-memory kill if it happens
- [ ] Record the extra cold-start time and how the model files reach Render (build time or first use)
- [ ] Remove the endpoint and point Render back at `main`; confirm `/health` is ok

**5. Hosted fallback (only if A and B both fail)**
- [ ] One hosted free option: latency for 20 chunks, rate limits, privacy note (lecture text leaves the system)

**6. Decide and record (about 15 min)**
- [ ] Decisions log entry: model, vector size, runtime, where it runs in dev and prod, how model files reach Render
- [ ] Max input tokens recorded as the upper limit for T08 chunk size
- [ ] Fake embedder behaviour written down: deterministic, same vector size, no download
- [ ] Dev/prod gap written down, or "none"
- [ ] Numbers filled in below; acceptance criteria ticked

## Results (fill in)
| Option | Model | Where | Install size | Load time | 20 chunks | Peak memory | Ranking ok? | Notes |
|---|---|---|---|---|---|---|---|---|
| | | Laptop | | | | | | |
| | | Laptop | | | | | | |
| | | Render | | | | | | |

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
- 04 · Deploy the skeleton

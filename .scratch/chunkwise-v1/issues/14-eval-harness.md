# 14 · Eval harness

Status: complete
Owner: You
Estimate: about 8 hours

## What to build
One command runs the pipeline on the golden PDFs and prints a report: retrieval hit rate, valid-question rate, grounded rate, level tag present, tokens used. A full run stays around 60k tokens so two runs fit inside Groq's daily free cap, and unchanged inputs reuse cached model outputs.

## Steps
1. Choose the golden set: 5 PDFs from at least 2 subjects, kept out of git -> verify: a manifest lists names and sizes
2. Reuse the 20 retrieval pairs and extend them to the full set -> verify: the pairs are reviewed
3. Build the runner with a mode that uses the fake adapters and a mode that uses the real ones -> verify: fake mode runs in seconds inside the test suite
4. Cache model outputs keyed by their inputs -> verify: a second run on unchanged inputs uses almost no tokens
5. Print a report and save a timestamped copy -> verify: two runs can be compared
6. Fail when a metric drops below the recorded baseline -> verify: deliberately worsen a prompt and watch it fail

## Acceptance criteria
- [x] One command runs the eval
- [x] Full real run is around 60k tokens or less
- [x] Cached re-run is nearly free
- [x] Baseline recorded and enforced

## Blocked by
- 11 · Difficulty levels
- 13 · Grounding check

## Verification (2026-10-30)
- Golden set: `backend/evals/golden_manifest.json` (5 PDFs, 2 subjects, pages, size, SHA-256); `evals/run.py` refuses to run if a PDF differs from the manifest.
- Retrieval pairs: the owner's reviewed 20 plus 8 new ones for the two IS2205 PDFs (28 in all). New pairs reviewed and accepted by the owner on 2026-10-31; production migrated to 0009 and T14 pushed.
- Fake mode: `uv run python evals/run.py --fake` runs every PDF through the real pipeline with the fake LLM and embedder (about a minute on the laptop, most of it Neon round trips); `test_fake_run_reports_every_metric` runs it inside the suite (about 20 s). 87 tests pass.
- First real run, recorded as the baseline (`backend/evals/baseline.json`): retrieval hit at 5 100%, at 1 68%; valid 97%; grounded 96%; level stored 100%; 9.8 questions per quiz; 0 failed; 34,139 tokens. The Hard quiz on `10-Evaluation` lost 2 of 11 questions to the grounding check and shipped with 9.
- Cached re-run: 0 tokens spent, identical metrics, PASSED.
- Deliberately worse prompt (run on one PDF to save the daily token cap): asking for 3 options changed nothing (the model copies the 4-option JSON example); telling the user prompt to use general knowledge changed nothing on L9 or `is2205-companion` (the system prompt still forbade outside knowledge, and L9's topic is its own content); changing both system and user prompts on `is2205-companion` gave grounded 91% (1 of 11 unsupported, caught and replaced) and the comparison FAILED: "grounded_rate is 0.91, below baseline 0.96 - 0.05".
- Notes: the margin was small, so the 5-point tolerance should not be loosened; a single bad PDF is diluted in a 5-PDF run. Model replies are cached in `backend/evals/output/llm_cache.json` and reports saved in `backend/evals/output/reports/` (both git-ignored).

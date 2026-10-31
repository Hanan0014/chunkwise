# 15 · Quality gate

Status: ready-for-human
Owner: You
Estimate: about 6 hours

## What to build
The human check that matters most: read 50 generated questions from the 5 PDFs and judge each one: correct, answerable from the cited page, right level. Tune until at least 85% pass.

## Steps
1. Generate 50 questions across the golden PDFs at mixed levels -> verify: the list is saved privately
2. Judge each: correct? answerable from the cited page? level right? -> verify: a table is filled in
3. Group the failures (wrong answer, ambiguous, not grounded, wrong level, weak wrong options) -> verify: the top two causes are named
4. Fix the top cause (prompt, retrieval or check), rerun the eval, re-judge a fresh sample of 20 -> verify: the pass rate moves toward 85%
5. Repeat for up to 3 rounds; if stuck below 85%, decide whether to lower the bar or narrow scope -> verify: the decision is logged

## Acceptance criteria
- [ ] At least 85% of the final 50 questions pass
- [ ] Failure analysis kept
- [ ] Eval baseline updated to the tuned values

## Blocked by
- 14 · Eval harness

## Progress
- Round 1 (2026-10-31): `evals/quality_sample.py round1` generated 50 questions (Easy 10, Medium 19, Hard 21: the `is2205-questions` Medium quiz shipped 9 after the grounding check, so one Hard question from the top-up filled the gap), 48,451 tokens. Sheet: `backend/evals/output/quality_round1.md` (git-ignored). Owner's verdicts: _pending_.

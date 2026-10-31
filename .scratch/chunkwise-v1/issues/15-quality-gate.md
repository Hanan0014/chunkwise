# 15 · Quality gate

Status: complete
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
- [x] At least 85% of the final 50 questions pass
- [x] Failure analysis kept
- [x] Eval baseline updated to the tuned values

## Blocked by
- 14 · Eval harness

## Progress
- Round 1 (2026-10-31): `evals/quality_sample.py round1` generated 50 questions (Easy 10, Medium 19, Hard 21: the `is2205-questions` Medium quiz shipped 9 after the grounding check, so one Hard question from the top-up filled the gap), 48,451 tokens. Sheet: `backend/evals/output/quality_round1.md` (git-ignored). Owner's verdicts: all 50 judged (2026-10-31).

## Result (round 1)
- **50/50 pass = 100%** (target 85%): Easy 10/10, Medium 19/19, Hard 21/21. No tuning round needed (steps 4 and 5 not required).
- Failure analysis: no question had a wrong answer or was unanswerable from its cited page. The only cause found is **wrong level, 3 of 50**, which does not fail a question under the agreed rule:
  - 18 (Medium, `is2205-questions` p3, minSdk/targetSdk/compileSdk order): owner says Easy.
  - 35 (Hard, `10-Evaluation` p13, characteristics of formative evaluation): owner says Medium.
  - 36 (Hard, `10-Evaluation` p30, why 3-5 users in usability testing): owner says Medium.
  Top cause: Hard questions sometimes ask for understanding rather than analysis (2 of 21 Hard), and one Medium question was plain recall. Second cause: none. Worth revisiting the Hard rubric if pilot users say Hard feels easy; not changed now.
- Earlier tickets found the opposite problem (Hard drifting outside the slides, T11); since the grounding check (T13), none of the 21 Hard questions here was ungrounded.
- Baseline: the pipeline was not changed in this ticket, so the T14 baseline (`backend/evals/baseline.json`, grounded 96%, valid 97%, 34,139 tokens) already measures it and stays as recorded.
- Caveat: one judge (the owner), who also knows the material well; the pilot (T17) is the second opinion.
- Kept privately: `backend/evals/output/quality_round1.md` and `.json` (the sheet with verdicts; git-ignored because it quotes the slides).

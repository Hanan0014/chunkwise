# 11 · Difficulty levels

Status: complete
Owner: You
Estimate: about 5 hours

## What to build
The student picks Easy, Medium or Hard. Each level has a written rubric (Easy: recall and recognize in simple wording; Medium: understand and apply; Hard: analyze and evaluate, master's-level reasoning) and every question stores its level.

## Steps
1. Write the three rubrics in plain words with two example questions each from a real PDF -> verify: a stranger could tell the levels apart from your rubrics
2. Add the level to the generation interface and prompts -> verify: tests confirm every question carries the requested level
3. Add the level picker to the UI -> verify: a quiz can be generated at each level
4. Generate all three levels for one PDF and read five questions from each -> verify: Hard is visibly harder than Easy; notes recorded

## Acceptance criteria
- [x] Rubrics written in the plan or repo docs
- [x] Every stored question has a level
- [x] Manual comparison notes recorded

## Blocked by
- 10 · Generate 10 MCQs end to end

## Verification (2026-10-30)
- Rubrics: `docs/DIFFICULTY.md`, with two example questions per level from `10-Evaluation.pdf` and a side-by-side table. The prompt uses the same text (`quiz.RUBRICS`); `test_the_rubrics_doc_matches_the_prompt` fails if they drift apart.
- Levels in tests: for each of easy, medium and hard, every generated and stored question carries the requested level and the prompt holds that level's rubric only; over HTTP `{"level": "hard"}` gives hard questions, an unknown level gets 422, no body gives medium. 63 tests pass.
- Migration 0007 (`quiz_questions.level`, old rows become medium) applied to Neon dev; the level picker is in the library screen.
- Step 4 (`evals/quiz_levels.py 10-Evaluation.pdf`, gpt-oss-120b, same chunks for every level): easy 10 valid, 2 calls, 1,987+968 tokens; medium 10 valid, 2 calls, 1,967+1,137; hard 10 valid, 2 calls, 1,993+1,795. Five per level written to `evals/output/levels_10-Evaluation.md` (git-ignored).
- Agent's reading: Easy is plain recall; Medium needs the idea understood; Hard is visibly harder (scenarios, trade-offs), but 2 of 5 Hard questions go beyond the slides ("three evaluators" is not in the lecture, which says 5 find 75-80%; one team-composition question is confusing and its answer debatable) and one explanation says "The excerpt". Hard questions are where grounding fails first: T13 should check them.
- Owner's verdict (2026-10-30): Hard is visibly harder, with some complex questions; but some questions are not in the slides and connect the slide content to topics outside them. Agreed with the agent's reading; handed to T13 (grounding check).

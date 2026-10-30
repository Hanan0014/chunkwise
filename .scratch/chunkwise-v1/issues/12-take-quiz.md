# 12 · Take a quiz

Status: complete
Owner: Agent
Estimate: about 5 hours

## What to build
A student answers a quiz, sees the score with explanations and source pages, and can see past attempts.

## Steps
1. Agent states assumptions and a step -> verify plan -> verify: you approve or adjust it
2. Write tests for scoring through the quiz interface: all correct, all wrong, partial, unanswered -> verify: the tests fail first
3. Implement scoring and attempt history -> verify: all green
4. Build the quiz-taking, results and history screens -> verify: a manual run shows score, explanations and source pages
5. Check privacy -> verify: one student cannot see another's attempts

## Acceptance criteria
- [x] Scoring covers the four cases above
- [x] Results show explanation and source page per question
- [x] History lists only the caller's attempts

## Blocked by
- 10 · Generate 10 MCQs end to end

## Verification (2026-10-30)
- Step 1: the agent stated assumptions and the plan; the owner approved it (decisions log, "Taking a quiz").
- Tests written first (13 failed before the code): all correct 10/10, all wrong 0/10, partly correct 3/10, unanswered counted as wrong (5 right + 5 blank = 5), answers that do not fit the quiz rejected, results carry answer, explanation and page, history newest first, another student's quiz and attempts not found. Over HTTP: the quiz sent to the browser has only question, options and level; submit, history and reopen work; another user gets 404 and an empty history; logged out gets 401. Full suite: 83 passed.
- Migration 0008 (`quiz_attempts`) on Neon dev.
- Manual run on dev in the browser: generated a Medium quiz on the PACT deck, answered 7 and left 3 blank (the screen warned "3 of 10 unanswered"), submitted: 3/10 with each question's answer, the correct answer, explanation and page; the attempt appeared under "Your results" (pact.pdf, 3/10, medium).
- Privacy on dev over HTTP: `t07-bob` sees an empty history and gets 404 for `t07-alice`'s attempt; Alice gets 200.
- Noticed: one generated question still said "the excerpt" (prompt v1.1 reduced this; it is not gone).

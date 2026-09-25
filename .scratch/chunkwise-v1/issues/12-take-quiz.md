# 12 · Take a quiz

Status: ready-for-agent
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
- [ ] Scoring covers the four cases above
- [ ] Results show explanation and source page per question
- [ ] History lists only the caller's attempts

## Blocked by
- 10 · Generate 10 MCQs end to end

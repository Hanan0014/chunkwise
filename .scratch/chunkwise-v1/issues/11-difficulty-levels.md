# 11 · Difficulty levels

Status: ready-for-human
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
- [ ] Rubrics written in the plan or repo docs
- [ ] Every stored question has a level
- [ ] Manual comparison notes recorded

## Blocked by
- 10 · Generate 10 MCQs end to end

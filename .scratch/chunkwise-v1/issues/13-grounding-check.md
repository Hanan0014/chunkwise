# 13 · Grounding check

Status: ready-for-human
Owner: You
Estimate: about 6 hours

## What to build
After generation, a second pass checks each question against its cited source text. Unsupported questions are dropped and replaced. To stay cheap on tokens, all 10 questions are checked in one call.

## Steps
1. Define 'supported' (the answer is stated or directly derivable from the cited page's text) and hand-label 10 example questions -> verify: the labels are written down
2. Add the check inside quiz generation (not a new public module) -> verify: tests with the fake LLM cover supported, unsupported and malformed check output
3. Replace dropped questions with bounded retries -> verify: there is a hard cap on extra calls, and a quiz may ship with fewer questions and says so
4. Compare the check's verdicts with your hand labels -> verify: agreement is recorded and the check's blind spots are noted

## Acceptance criteria
- [ ] Unsupported questions never reach the student
- [ ] Extra calls per quiz are capped
- [ ] Agreement with hand labels recorded
- [ ] Tokens per quiz including the check recorded

## Blocked by
- 10 · Generate 10 MCQs end to end

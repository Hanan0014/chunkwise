# 13 · Grounding check

Status: complete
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
- [x] Unsupported questions never reach the student
- [x] Extra calls per quiz are capped
- [x] Agreement with hand labels recorded
- [x] Tokens per quiz including the check recorded

## Blocked by
- 10 · Generate 10 MCQs end to end

## Verification (2026-10-30)
- Definition of supported and the design: decisions log. Planned as one check call for all 10; measured at 3,836 tokens on a text-heavy PDF, so the check runs once per group of 5 (largest call now 2,726).
- Tests (fake LLM, offline): the check sees each question with its page text and correct answer; an unsupported question is dropped and replaced; replacements that also fail leave a shorter quiz (8); a missing verdict counts as unsupported; a malformed check is retried once and fails the quiz if still malformed; extra calls stay within `MAX_EXTRA_CALLS` (8). 70 tests pass.
- Real Groq (gpt-oss-120b, `evals/quiz_models.py`), every quiz 10 questions after the check, 4 calls: `is2205-questions` 7,494+2,487 tokens, largest call 2,726; `is2205-companion` 4,394+1,911, largest 1,805; `10-Evaluation` 4,529+1,603, largest 1,692.
- For T16: a quiz with the check costs 6.1k-10k tokens, above Groq's 8k tokens per minute for this model, so a text-heavy quiz waits mid-way; 200k tokens a day is about 20-30 quizzes a day across all users.
- A shorter quiz says so in the library screen.
- Hand labels: 10 questions (5 Medium, 5 Hard from the T11 run on `10-Evaluation.pdf`) in `backend/evals/grounding_labels.json`; label sheet with page text in `backend/evals/output/grounding_label_sheet.md`. Owner's labels (2026-10-30): all 10 supported.
- Agreement (`evals/grounding_agreement.py`, gpt-oss-120b, 2 check calls, 2,489+579 tokens): 9/10 = 90%. The one disagreement is question 7 (Hard, p41: "employ three evaluators"): the check says unsupported, the owner said supported. Page 41's text only describes a curve and page 42 says 5 evaluators find 75-80%; "three" appears in neither, so by the text the check is right. The owner may have judged from the chart image on slide 41.
- Blind spots: (1) the check reads only page text, never images, so questions built on charts or diagrams are dropped even when a student could answer them from the slide (it fails safe); (2) all ten hand labels were "supported", so this sample cannot show how often the check lets a clearly unsupported question through; T14 should add unsupported examples. Question 8 (team composition, p54), which the agent found debatable in T11, was passed by both the owner and the check.

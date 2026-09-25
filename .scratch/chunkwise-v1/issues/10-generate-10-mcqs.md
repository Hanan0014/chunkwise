# 10 · Generate 10 MCQs end to end

Status: ready-for-human
Owner: You
Estimate: about 8 hours

## What to build
For a ready document, produce 10 valid MCQs at Medium level using Groq: choose sections spread across the document, retrieve chunks, ask for structured output, validate, retry on failure and store the quiz. Every LLM call stays under about 4k tokens because the free tier caps tokens per minute and per day. Includes the LLM seam: a Groq adapter and a fake for tests.

## Steps
1. Define the LLM interface (ask for a structured answer, get validated data) with a Groq adapter and a fake adapter -> verify: tests run with no network and no quota use
2. Define the quiz shape: 4 options, exactly one correct, a one-line explanation, and a source page that exists in the document -> verify: tests reject each way an answer can be malformed
3. Choose sections so questions cover the document, not one page -> verify: on a 20-page PDF the questions cite several distinct pages (set the number after seeing results)
4. Write prompt v1 and retry on invalid output and on rate-limit responses, waiting between tries -> verify: simulated failures recover and retries are capped
5. Compare two Groq models on the three PDFs for valid-output rate and speed, then pick one -> verify: comparison notes are in the decisions log
6. Store the quiz and add a plain 'generate quiz' button and display -> verify: an end-to-end run from a real upload works; time and tokens per quiz are recorded

## Acceptance criteria
- [ ] 10 valid questions on each of the 3 PDFs
- [ ] Tokens per quiz recorded (feeds the limits ticket)
- [ ] No call exceeds about 4k tokens
- [ ] Retries are bounded
- [ ] Tests pass offline

## Blocked by
- 09 · Retrieve: top-k chunks with page numbers

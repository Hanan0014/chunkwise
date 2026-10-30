# 10 · Generate 10 MCQs end to end

Status: complete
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
- [x] 10 valid questions on each of the 3 PDFs
- [x] Tokens per quiz recorded (feeds the limits ticket)
- [x] No call exceeds about 4k tokens
- [x] Retries are bounded
- [x] Tests pass offline

## Blocked by
- 09 · Retrieve: top-k chunks with page numbers

## Verification (2026-10-30)
- Tests: 17 quiz tests (unit + HTTP) run with the fake LLM: no network, no quota. They cover 10 questions from 2 calls of 5 excerpts, coverage of at least 8 pages on a 20-page PDF, each malformed shape (3 options, repeated option, bad index, multi-line or empty explanation, page not given, empty question, non-JSON), recovery from bad output, keeping valid questions and asking only for the rest, capped rate-limit waits, giving up after 3 attempts or 3 waits, not-ready and owner-only. Full suite: 58 passed.
- Model comparison (`evals/quiz_models.py`, real Groq, T07's three test PDFs): see the decisions log. Final run, gpt-oss-120b, prompt v1.1: `is2205-questions` 10 valid, 2 calls, 3,295+1,419 tokens, largest call 2,585, 5 pages; `is2205-companion` 10 valid, 2 calls, 2,042+967, largest 1,594, 4 pages; `10-Evaluation` 10 valid, 2 calls, 1,897+1,230, largest 1,774, 10 pages.
- Coverage: on the 52-page PACT deck the questions cite 9 different pages; on the 89-page `10-Evaluation` deck 10. The two 5-page notes cite 4-5 pages (every page they have with enough text).
- End to end on Neon dev: uploaded `07- PACT Analysis and Task Analysis.pdf` in the browser, clicked Generate quiz: 10 questions shown with answers, explanations and pages; 2 calls, 1,841+1,062 tokens. Two more quizzes over HTTP took 5.3 s and 5.7 s.
- Found on the way: hidden reasoning tokens (fixed with `reasoning_effort: low`); a 5-page PDF got a question citing page 6 (rejected by validation, as designed); Neon dropped a connection held open during LLM calls (the quiz module now ends its database read before calling the LLM).
- Live (2026-10-30): deployed `c9c6de5` with `GROQ_API_KEY` on Render. The first live tries failed with HTTP 500 because production was still at `0005` (`relation "quizzes" does not exist`; the browser showed it as "Could not reach the server"); Groq itself had answered (2 calls, 1,604+1,064 tokens). After the owner migrated production to `0006`, quiz generation works on the live site.

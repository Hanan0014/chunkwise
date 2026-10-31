# 18 · Modules: group a module's PDFs and quiz across them

Status: complete
Owner: Agent (the owner asked the agent to complete it)
Estimate: about 6 hours

## What to build
A student creates a module (for example "HCI") and uploads each lecture PDF into it. They can still generate a quiz from one PDF, and can also generate one quiz from all the ready PDFs in the module, to test the whole module. Each question shows which PDF and page it came from. Idea from the owner after trying T11 (2026-10-30).

## Steps
1. Decide the module shape (a document belongs to at most one module; documents without a module still work) and record it in the decisions log -> verify: the decision is logged before code
2. Store modules per owner and let a document belong to one -> verify: a test proves user A cannot see or use user B's module
3. Create a module, pick it at upload, and group the library by module -> verify: a manual upload lands in the chosen module
4. Module quiz: spread the 10 chunks across all ready PDFs in the module, and give each question its PDF and page -> verify: on a 3-PDF module the questions cite all 3 PDFs
5. Run the grounding check from T13 on module quizzes too -> verify: ungrounded questions are dropped as for single-PDF quizzes
6. Record tokens and time per module quiz -> verify: every call stays under about 4k tokens

## Acceptance criteria
- [x] Only the owner can see or use a module
- [x] A quiz from one PDF still works as before
- [x] A module quiz covers every ready PDF in the module
- [x] Every module-quiz question names its PDF and page
- [x] No call exceeds about 4k tokens; tokens per module quiz recorded

## Blocked by
- 13 · Grounding check

## Verification (2026-10-31)
- Design: decisions log ("Modules"). "Module" on screen, `Course` in code. Migration 0010 (courses, documents.course_id, quizzes.owner_id/course_id with one-source check, quiz_questions.source_name; existing quizzes backfilled) applied to Neon dev with upgrade, downgrade, upgrade; 0 quizzes left without an owner.
- Tests (written first): owner-only modules and unique names per student; upload into a module and move a PDF in or out; another student's module refused everywhere; spread across 3 PDFs takes chunks from each; a 3-PDF module quiz cites all 3 with pages that exist in each PDF and labels unique within each call; a single-PDF quiz names its PDF; module quizzes count toward the daily limit, show "Module: <name>" in history and are purged after 7 days; HTTP: create, duplicate (409), blank name (422), upload into, move, module quiz (Hard), other student 404. 103 tests pass.
- Real Groq, 3-PDF module (`10-Evaluation`, `07- PACT…`, `is2205-companion`), Medium: 10 questions citing all 3 (4/3/3), each mapped to its real page (spot-checked against the slides), 6 calls, 7,142+2,424 tokens, largest call 2,023, 10 of 11 grounded.
- Browser on dev: created module "HCI", moved two ready PDFs into it with the picker, "Quiz on the whole module" gave 10 questions (5 from each PDF, each showing "From <pdf>"); results show "(pdf, page N)" and the attempt is labelled "Module: HCI". It waited about 40 s on Groq's per-minute token limit, right after the real run above.
- Single-PDF quizzes are unchanged: the cached eval run spent 0 tokens and PASSED the T14 baseline (grounded 96%, valid 97%).
- Limit: with more than 10 PDFs in a module, a quiz covers 10 of them, chosen evenly.

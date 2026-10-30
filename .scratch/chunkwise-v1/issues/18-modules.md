# 18 · Modules: group a module's PDFs and quiz across them

Status: ready-for-human
Owner: You + Agent (decide who writes what when it starts)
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
- [ ] Only the owner can see or use a module
- [ ] A quiz from one PDF still works as before
- [ ] A module quiz covers every ready PDF in the module
- [ ] Every module-quiz question names its PDF and page
- [ ] No call exceeds about 4k tokens; tokens per module quiz recorded

## Blocked by
- 13 · Grounding check

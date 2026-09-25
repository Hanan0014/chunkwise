# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes, merged with this project's rules.
They bias toward caution over speed. For trivial tasks, use judgment.

Before coding, read `plan.md` (scope, decisions) and `docs/ARCHITECTURE.md` (modules, seams).
Work one ticket at a time from `.scratch/chunkwise-v1/issues/`.

## 1. Think before coding
Don't assume. Don't hide confusion. Surface tradeoffs.

- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them. Don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity first
Minimum code that solves the problem. Nothing speculative.

- No features beyond what was asked.
- No abstractions for single-use code.
- No flexibility or configurability that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical changes
Touch only what you must. Clean up only your own mess.

- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it. Don't delete it.
- Remove imports, variables and functions that YOUR changes made unused.

The test: every changed line traces directly to the ticket.

## 4. Goal-driven execution
Define success criteria. Loop until verified.

- "Add validation" becomes "write tests for invalid inputs, then make them pass".
- "Fix the bug" becomes "write a test that reproduces it, then make it pass".
- "Refactor X" becomes "ensure tests pass before and after".

For multi-step work, state a brief plan:
1. [Step] -> verify: [check]
2. [Step] -> verify: [check]

## Project rules
- **Ownership.** The owner hand-writes: chunking, embedding, retrieval, LLM seam, quiz generation and validation, grounding check, eval harness. An agent may scaffold accounts, deployment, UI, limits, and may write tests for anything. The agent explains design choices when asked and does not write hand-owned code unless asked.
- **v1 limits.** One LLM provider (Groq). No gateway layer, no Redis, no hybrid search, no reranker. Those are v2.
- **Design language.** Use the terms in `docs/ARCHITECTURE.md` exactly: module, interface, implementation, seam, adapter, depth, leverage, locality.
- **Secrets and data.** Never commit keys, `.env` files or lecture PDFs.
- **Decisions.** A decision not in the plan's decisions log goes in the log before code is written.
- **Ticket workflow.** (1) Confirm blockers are done. (2) State assumptions and a step -> verify plan. (3) Write the check first where sensible. (4) Keep the diff small. (5) Tick the acceptance criteria and record any decision.

These guidelines are working if: fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

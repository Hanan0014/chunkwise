# Chunkwise: v1 Plan

Read this before touching code. Tickets live in `.scratch/chunkwise-v1/issues/` (one file per ticket).
Last updated: 2026-09-22.

## 1. Goal

A student uploads a PDF and gets an MCQ quiz generated from it.

- v1 users: the owner + about 10 classmates. Not public. Free tiers only ($0).
- Learning goal: learn AI engineering by shipping a real system (embeddings and vector search with Hugging Face, LLM calls, FastAPI, evaluation, deployment). No tutorial-following.

## 2. Working agreement

Full text in `CLAUDE.md`. In short: think before coding, simplicity first, surgical changes, goal-driven execution (every ticket has a step -> verify list and acceptance criteria).

**Ownership**
- Hand-written by the owner (this is the learning): chunking, embedding, retrieval (T08, T09), LLM seam, quiz generation and validation (T10, T11), grounding check (T13), eval harness (T14). Plus the human tickets T01, T02, T05, T15, T17.
- An AI agent may scaffold: T03, T04, T06, T16, and the UI parts of T07 and T12. The owner reviews every diff.
- An agent may write tests for any ticket. It must not write hand-owned code unless asked, and must explain design choices when asked.

## 3. Dev machine

- Since 2026-10-19: laptop with Ubuntu 24.04 LTS, Intel i7-7820HQ (x86_64), 15 GB RAM. Details in T01. (T01 to T03 were done on a borrowed 2017 Intel Mac, 8 GB RAM.)
- **No Docker, no local Postgres, no Redis.** Database work uses Neon branches `dev` and `test`.
- **Python 3.12, pinned.** Render deploys on 3.12 and `uv.lock` is built for it. (The original reason, PyTorch's last macOS Intel wheels stopping at 3.12, no longer applies.)
- Python via uv, Node 22 LTS via nvm, VS Code with 7 extensions.
- Commands: `SETUP.md`. Check script: `scripts/check-env.sh`.

## 4. Scope

**In v1:** modules that group a module's PDFs, with a quiz from one PDF or the whole module (T18, added 2026-10-30), PDF upload and parsing, page-aware chunking, HF embeddings + pgvector search, MCQ generation with one free model (Groq), grounding check, take-quiz UI, invite-code accounts (JWT), eval script, minimal React UI (login, library, quiz, results).

**Out of v1 (v2 candidates):** hybrid search + reranker, gateway with fallback/Redis cache/rate limits, PPTX, Google sign-in, difficulty inference, flashcards, public `/ask`, observability, public launch, mobile app.

**Parked:** the cooking-assistant agent (project 2).

## 5. Stack and flow

- Backend: Python 3.12, FastAPI, Pydantic, Postgres + pgvector. SQLAlchemy 2.x + Alembic by default.
- Embeddings: small Hugging Face model (384-dim class). How it runs is decided by spike T05.
- LLM: Groq free tier only. Keep each call under about 4k tokens.
- Frontend: Vite + React + Tailwind. Four screens: login, library, quiz, results.
- Hosting: Render free (API + static frontend) + Neon free (Postgres/pgvector).
- Background work: no separate worker on Render free. Ingestion and generation run inside the API process, with job status in Postgres.
- Module design and seams: `docs/ARCHITECTURE.md`.

**Flow**
1. Upload PDF -> text per page -> chunk (page-aware) -> embed -> pgvector.
2. Student picks difficulty -> retrieve chunks -> Groq returns JSON MCQs -> validate -> grounding check -> store.
3. Student takes the quiz -> score, explanation, source page -> history.

## 6. Decisions log (accepted)

| Decision | Choice |
|---|---|
| Quiz format | 10 MCQs, 4 options, 1 correct, one-line explanation, source page, difficulty tag |
| Difficulty | Student picks Easy / Medium / Hard. Easy = recall/recognize, Medium = understand/apply, Hard = analyze/evaluate (master's-level reasoning) |
| Input | Text-based PDF, max 150 pages (raised from 20 in T07), max 10 MB. Scanned PDFs rejected with a clear message |
| Auth | Invite-code signup, email + password, JWT |
| Users | Owner + about 10 classmates |
| Model | Groq free tier only. Users see a notice that PDFs go to a third-party free tier |
| Hosting | Render free + Neon free |
| Tooling | No Docker locally; uv for Python, nvm for Node (Ubuntu laptop since 2026-10-19; the Mac used no Homebrew) |
| PDF library | Start with a permissively licensed one (e.g. pypdf). Swap only if extraction quality fails (T07) |
| Seams | Two only: LLM client and embedder (real + fake each). Nothing else gets a seam in v1 |
| Quality tooling | pre-commit (ruff-check, ruff-format, trailing-whitespace, end-of-file-fixer, check-yaml, check-added-large-files) run locally on every commit; GitHub Actions runs lint + test on every push/PR. Both live in T02, hand-written by the owner as a learning target, not scaffolded |
| T02 architecture audit (2026-09-28) | No disagreements with `docs/ARCHITECTURE.md`; tracked folder layout matches the T02 stage. Files explicitly deferred to T03 remain absent. |
| T03 database wiring (2026-09-28) | Application queries use pooled `DATABASE_URL`; Alembic requires direct `DATABASE_URL_UNPOOLED`. A temporary one-column `walking_skeleton` table provides a real upgrade/downgrade check and is not a domain table. |
| T04 deploy config (2026-10-19) | Render is configured in the dashboard, not a `render.yaml` (one fewer file; steps live in the README). API builds with `pip install .` on Python 3.12. Frontend reads the API address from build-time `VITE_API_URL`; API reads the allowed page origin from `FRONTEND_ORIGIN`. Production uses the Neon default branch, migrated once from a laptop with `DATABASE_URL_UNPOOLED`. |
| Dev machine change (2026-10-19) | Development moves from the borrowed Intel Mac to an Ubuntu 24.04 laptop (i7, 15 GB RAM). Python stays pinned to 3.12 to match Render and `uv.lock`. `scripts/check-env.sh` supports Linux and macOS. T05 measures on this laptop instead of the Mac. |
| Embedder (T05, 2026-10-20) | `BAAI/bge-small-en-v1.5`, 384 dimensions, max 512 input tokens, via fastembed (ONNX) in the API process with 1 thread and batch size 1, in dev and prod. Render free: 343 MB peak, 14.5 s per 20 chunks (misses the 10 s criterion; accepted for retrieval quality, $0 and privacy). Rejected: PyTorch (750 MB), MiniLM (weaker retrieval), Voyage (3 requests/min without a card, text leaves the system). Numbers in T05. |
| Accounts (T06, 2026-10-20) | Passwords: Argon2id (`argon2-cffi`) at OWASP's minimum profile (19 MiB, 2 passes, 1 lane) to stay light on Render's 512 MB. Tokens: JWT HS256 (`PyJWT`), 7-day expiry, signed with `JWT_SECRET`; sent as `Authorization: Bearer`, kept in the page's `localStorage` because page and API are different sites on `onrender.com` (cookies would be third-party); logout deletes the token client-side. Invite codes: random, with `max_uses`, used count increased atomically. Owner creates codes with a CLI (`python -m app.accounts.cli`). Login errors never say whether the email exists. |
| Page limit (T07, 2026-10-29) | Raised from 20 to 150 pages. Every real lecture deck sampled (11 HCI decks) has 46-127 pages, so 20 would reject all of them. Cost: embedding scales with pages (T05: about 14.5 s per 20 chunks on Render), so a 127-page deck may take minutes to ingest; T08 measures it. |
| PDF parser (T07, 2026-10-29) | pypdf, kept. Evidence: compared with poppler `pdftotext` and the rendered page image on text notes (`is2205-questions` p3), code/diagram notes (`is2205-companion` p1) and a slide deck (`10-Evaluation` p20): same words, nothing missing. pypdf puts slide footers first and keeps the footer on every slide (a chunking concern for T08). Speed: 127 pages in 0.8 s, 50 MB peak memory. |
| Scanned PDFs (T07, 2026-10-29) | A page "has no text" when pypdf's text is empty after stripping whitespace. Reject the upload when more than half its pages have no text; otherwise accept and keep empty pages with blank text so T08 skips them. Picture-only slides are normal (`L9` has 7 of 54). |
| Document storage (T07, 2026-10-29) | Keep the text of each page in Postgres, not the PDF file (Render's disk is wiped on restart; Neon free has 0.5 GB). A document belongs to one user; any other user gets 404, never 403, so ids leak nothing. |
| T07 ownership (2026-10-29) | The owner asked the agent to write the parsing code for T07 too, explaining each step. |
| Chunking (T08, 2026-10-29) | Page-aware: a chunk never crosses a page, so each chunk has exactly one page number. Each page's text is split into word windows of at most 200 words with 40 words of overlap (parameters; T09 tunes them by retrieval hit rate). 200 words is about 270 tokens, under bge's 512-token input limit. Pages with no text are skipped. |
| Ingest jobs (T08, 2026-10-29) | Run with FastAPI `BackgroundTasks` inside the API process, one at a time (a process-wide lock) so two embeddings never share Render's 512 MB. Status in Postgres: queued -> processing -> ready, or failed with a reason. On startup, queued and processing jobs are marked failed ("server restarted"), because the in-memory queue is lost on restart. Re-running a document replaces its chunks in one transaction, so ingestion is idempotent. Documents uploaded in T07 (status "uploaded") are marked failed by the migration and must be uploaded again. |
| Vector storage (T08, 2026-10-29) | `chunks` table with `vector(384)` and an HNSW index for cosine distance; the migration enables the `vector` extension if missing. Embedder seam: `embed(texts) -> vectors`; adapters: fastembed (production, loaded on first use) and a deterministic fake (tests). |
| T08 ownership (2026-10-29) | The owner asked the agent to write T08 too, explaining each step. |
| Retrieval search (T09, 2026-10-29) | Exact cosine search inside Postgres: `ORDER BY embedding <=> query LIMIT k` over one document's chunks, so only k rows cross the network. First tried ranking in Python after loading the document's vectors: 93 vectors are 440 KB as text and took 4-25 s from the laptop, versus 0.07-0.34 s in Postgres. The T08 HNSW index is dropped (migration 0005): a filtered HNSW search (`WHERE document_id = ...`) can return fewer than k chunks, and with at most about 160 chunks per document an exact sort is fast. Retrieval tests need pgvector, so they run on real Postgres (`TEST_DATABASE_URL`, a Neon `test` branch) in a throwaway schema per test, and skip when it is not set (CI for now). Another user's document is reported as not found. No query prefix (as tested in T05). |
| Retrieval eval set (T09, 2026-10-29) | 20 hand-written question -> expected page(s) pairs in `backend/evals/retrieval_questions.json`, over the three larger golden decks (`10-Evaluation`, `07- PACT…`, `L9`). The two 5-page IS2205 notes are left out: with 5 pages, any page is always in the top 5. A hit = an expected page appears among the pages of the top 5 chunks. |
| T09 ownership (2026-10-29) | The owner asked the agent to write T09 too, and explain it afterwards. |
| Chunk size (T09, 2026-10-29) | Keep 200 words with 40 overlap. Top-5 hit rate on the 20 eval questions (laptop, real model): 200/40 = 20/20 (100%), 100/20 = 19/20 (95%); expected page ranked first: 12/20 vs 13/20. Smaller chunks also put the same page in the top 5 twice, so fewer distinct pages reach the quiz. Caveat: the agent wrote the questions after reading the slides, so the rate is likely optimistic; T14 adds harder questions. |
| Quiz generation (T10, 2026-10-30) | 10 Medium questions per quiz from 2 LLM calls of 5 questions, each given 5 chunks (about 1,400 tokens of text), so every call stays under about 4k tokens. The 10 chunks are spread evenly from the first to the last page, skipping chunks under 30 words (title slides); retrieval chooses them (`retrieval.spread`). A question is valid when it has 4 different options, exactly one correct, a one-line explanation and a source page that is one of the pages given to that call. Options are shuffled after validation (models favour the first slot). Runs inside the request; Groq is fast enough that a background job is not needed yet. |
| LLM seam (T10, 2026-10-30) | `complete_json(system, user) -> reply text + token counts`. Adapters: Groq (plain HTTP to its OpenAI-compatible chat endpoint with JSON mode, no SDK) and a fake (tests, offline). Invalid output: up to 3 tries per call. Rate limit (429): wait what Groq asks, at most 30 s, up to 3 times. |
| T10 ownership (2026-10-30) | The owner asked the agent to write T10 too, and explain it afterwards. |
| Groq model (T10, 2026-10-30) | `openai/gpt-oss-120b` with `reasoning_effort: low`. Llama 3.3 70B is no longer offered by Groq; the available text models were gpt-oss-20b, gpt-oss-120b and qwen3.8-27b. Both gpt-oss models gave 10 valid questions on all 3 test PDFs; 120b wrote more "understand and apply" questions (20b leaned to recall) at about the same token cost, and both share the same free-tier limits. `reasoning_effort: low` cut the reply from 1,284 to 401 tokens on one call (hidden thinking counts as output). Prompt v1.1 forbids mentioning pages or "the excerpt" (leaks fell to 1 of 30), and each call asks for 1 spare question so one rejected question does not cost a full retry: every quiz then took 2 calls. Measured per quiz: 3.0k-4.7k tokens, largest call 2,585 tokens, about 5.5 s from the laptop. |
| Difficulty levels (T11, 2026-10-30) | Rubrics live in `docs/DIFFICULTY.md` with two example questions per level; the prompt uses the same rubric text (`quiz.RUBRICS`). The student picks the level (`POST /documents/{id}/quizzes` with `{"level": "easy" | "medium" | "hard"}`, default medium); it is stored on the quiz and on every question (migration 0007; existing questions become medium, which they were). The model does not label levels itself: the stored level is the one requested, and the owner checks by reading that Hard is harder. |
| T11 ownership (2026-10-30) | The agent writes the rubrics, code and tests; the owner judges step 4 (is Hard visibly harder than Easy) and the verdict goes into the notes. |
| Modules added to v1 (T18, 2026-10-30) | After trying T11 the owner asked for modules: a student groups a module's lecture PDFs and generates a quiz from one PDF or from all of them. Added as ticket 18, built after the grounding check (T13) because a quiz across many PDFs gives the model more room to drift outside the slides, and before the pilot (T17) so classmates can try it. Same token budget: 10 questions in 2 calls. |
| Grounding check (T13, 2026-10-30) | "Supported" means: (1) the correct option is stated in, or follows directly from, the cited page's text; (2) no other option is also correct by that text; (3) answering needs nothing beyond that text and plain common sense. After generation, each group of 5 questions is checked in one LLM call against the text it was written from on its cited pages (2 check calls per quiz, not one per question). Planned as one call for all 10, but measured at 3,836 tokens on a text-heavy PDF, at the edge of the 4k-per-call rule; per group each check is about 2k, for the same total. Unsupported questions are dropped, then one replacement round per group: regenerate only what is missing (one try) and check the replacements. A malformed check reply is retried once; if it is still malformed the quiz fails, because unchecked questions must not reach the student. Extra calls per quiz are capped at 8 (per group: check, its retry, replacement, recheck). A quiz may ship with 5 to 9 questions and says so; under 5 it fails. |
| T13 ownership (2026-10-30) | The agent writes the definition, code and tests; the owner hand-labels 10 questions and the check is compared against those labels. |
| Taking a quiz (T12, 2026-10-30, plan approved by the owner) | Correct answers, explanations and source pages are not sent to the browser until the student submits, so the score means something; the T10 "Show answer" display is replaced by the results screen. Scoring happens on the server; an unanswered question counts as wrong and the student is told how many are blank before submitting. A quiz can be taken again; each submission is a separate attempt. History lists only the caller's attempts, newest first; another student's attempt is reported as not found. Attempts are stored in `quiz_attempts` (migration 0008) with the answers and the score. |
| Eval harness (T14, 2026-10-30) | Golden set: 5 PDFs from 2 subjects (mobile development: `is2205-questions`, `is2205-companion`; HCI: `10-Evaluation`, `07- PACT…`, `L9`), listed with pages, size and SHA-256 in the tracked `backend/evals/golden_manifest.json`; the PDFs stay git-ignored. One command, `uv run python evals/run.py` (`--fake` for the fake LLM and embedder, `--update-baseline` to record): retrieval hit rate at 5 and at 1 (the 5-page notes make top 5 trivial), valid-question rate, grounded rate, level stored on every question, questions per quiz, tokens. One quiz per PDF with the levels rotated. The quiz records how many questions the model proposed, how many were valid, checked and supported (migration 0009), so the harness reads real counts. Every model reply is cached by model and prompts; the option shuffle is seeded in the harness so check prompts repeat and hit the cache. `backend/evals/baseline.json` is tracked; a run fails when a rate is more than 5 points below baseline or a run spends more than 60k tokens. |
| T14 ownership (2026-10-30) | The agent builds the harness and writes the new retrieval pairs; the owner reviews the pairs and the deliberately worsened run. |
| Quality gate rule (T15, 2026-10-31) | A question passes when its marked answer is correct and it is answerable from the cited page (the plan's done-criterion). The level is judged too: a wrong level is recorded as a failure cause but does not fail the question on its own. Sample of 50 from the 5 golden PDFs: Easy 10 (`is2205-companion`), Medium 20 (`is2205-questions`, `L9`), Hard 20 (`10-Evaluation`, `07- PACT…`), topped up with extra Hard quizzes if the grounding check ships fewer than 10. The owner judges every question; the agent generates, tallies and tunes. |
| Quality gate result (T15, 2026-10-31) | Round 1 met the target: 50/50 questions correct and answerable from the cited page (owner's verdicts), so no tuning round and the T14 baseline stays as recorded. Level fit 47/50 (two Hard questions were Medium, one Medium was Easy); the Hard rubric is left as is unless pilot users find Hard too easy. Done-criterion 1 (50 questions reviewed, at least 85%) is met. |
| Limits (T16, 2026-10-31) | Groq headers checked 2026-10-31: 1,000 requests/day and 8,000 tokens/minute for gpt-oss-120b; the 200k tokens/day cap is not in the headers (plan figure). Measured tokens per quiz: T14 average 6.8k, T15 average 8.1k, Hard up to 10k; planned at 9k. Keep 40k a day for one eval run plus margin, leaving 160k for students: about 17 quizzes a day in all (about 100 requests, far under 1,000, so tokens bind). Each student may generate 3 quizzes a UTC day (resets 05:30 in Sri Lanka); new quizzes stop for everyone once today's stored quizzes used 160k tokens, with a 'come back tomorrow' message. Counts come from the quizzes table (each quiz records its tokens); a failed generation spends tokens but is not counted, accepted because failures are rare. A document and everything made from it (pages, chunks, quizzes, attempts) is deleted 7 days after upload, at startup and hourly while the API is awake (Render free has no cron). A notice at sign-up and upload says PDFs go to Groq, a third-party AI on a free plan, and are deleted after 7 days. |
| Modules (T18, 2026-10-31) | Called "Module" on screen and `Course` in code, because docs/ARCHITECTURE.md reserves "module" for code modules. A course belongs to one student (name unique per student); a document belongs to at most one course (`documents.course_id`, set at upload or later; deleting a course is out of scope). A course quiz takes 10 chunks across the course's ready PDFs, interleaved so every PDF gets at least one when there are 10 or fewer; with more than 10 PDFs, 10 are chosen evenly and the quiz covers those. It uses the same prompt, validation, grounding check and 2 calls of 5 as a single-PDF quiz: within each call the excerpts are labelled page 1, 2, ... so two PDFs' pages cannot collide, and each question is mapped back to its real PDF and page (`quiz_questions.source_name`). `quizzes` gains `owner_id` (backfilled from documents), an optional `course_id`, and `document_id` becomes optional; exactly one of the two is set. Ownership, the daily limits and history use `quizzes.owner_id`. The 7-day purge now also deletes quizzes older than 7 days, since a course quiz is not tied to one document. Migration 0010. |
| T18 ownership (2026-10-31) | The owner asked the agent to complete T18. |
| UI redesign added (T19, 2026-10-31) | The owner finds the UI plain and asked for a redesign built on the principles of their HCI lecture slides: a project skill (`.claude/skills/hci-ui-design/`, principles in our own words, no copied slide text), then a calm study-app look (soft green identity, clearer hierarchy, light and dark mode) that works on phones, tablets and laptops. Agent-owned UI work. Done before the pilot (T17 now also waits on T19) so classmates test the new design. |
| UI design system (T19, 2026-10-31) | Colour tokens as CSS variables with a light and a dark set chosen by `prefers-color-scheme`, every text colour checked for WCAG AA; DM Sans for text, Manrope for headings; one spacing scale, one radius, one button style per role (primary, secondary, ghost). Layout: one column below 1024 px (max 720 px wide), and from 1024 px a two-column dashboard (library on the left; today's allowance and results on the right). A top bar with the brand and log out replaces the walking-skeleton header; server status appears only when the server is waking up or unreachable. The quiz level is chosen once for the library (Easy, Medium, Hard) instead of on every PDF; each PDF card has one primary action ("Quiz me"); failed uploads collapse into "Needs attention". Quiz taking shows progress and large option rows; results show a score ring and labelled answers. No behaviour change. |
| UI revision after owner review (T19, 2026-10-31) | The owner asked for a full restructure and a new palette. Palette "Soft spring" (Figma's colour-combination article, which gives names only): cornflower blue for actions and focus, muted green for success and correct answers, cool off-white surfaces; exact values chosen here and checked for WCAG AA in light and dark. Structure like ChatGPT: a sidebar lists the student's modules (with a drawer on phones); choosing one shows only that module's PDFs, module quiz and upload; "Results" is its own page; today's allowance and log out sit at the foot of the sidebar. "+ New module" opens an empty start page: the first PDF uploaded there gets a new module named after it (file name without the extension, leading lecture numbers and dashes), or a name the student types; the name gets " 2", " 3"... if taken. The frontend uploads first, then creates the module and moves the PDF in, so a rejected upload leaves no empty module. PDFs uploaded before this, with no module, appear under "Unsorted". Rename and delete of modules are not included. No backend change. |
| Delete and reorder PDFs (T19, 2026-10-31) | Owner's request. Each PDF card gets Delete (asks to confirm; removes the PDF with its pages, chunks and its own quizzes and results; module quizzes keep their questions) and a drag handle to reorder; "Move to" is removed and quiz buttons drop the level suffix (the level picker stays). The order is saved on the server so it survives a refresh and other devices: `documents.position` (migration 0011, existing PDFs numbered in upload order), a new upload goes last, and `PUT /documents/order` takes the student's document ids in their new order. Dragging uses pointer events so it works with mouse and touch; the handle also moves a card with the arrow keys. `DELETE /documents/{id}`; CORS allows DELETE. Agent-written ingest code, as with T07/T08 at the owner's request. |
| Quiz answers and theme (T19, 2026-10-31) | Owner reported a review showing C after choosing D. Cause, reproduced in headless Chrome: a mouse or touch choice leaves focus on the hidden radio, so a later ↑/↓ (pressed to scroll) moves the answer to the neighbouring option with no visible sign. Fix: after a pointer choice the option releases focus, so arrows scroll the page; keyboard choices keep native radio arrows. Server path covered by `test_the_review_shows_exactly_the_option_the_student_clicked`. Theme: light is the default with black text (21:1) and muted text `#3a3f47` (≥ 8.8:1 on every light surface); dark mode is a toggle (sidebar footer and welcome bar) saved in localStorage and applied before first paint, no longer following the OS setting. |
| PDF summaries; search removed (T20, 2026-10-31) | Owner's request, a v1 scope addition. A "Summarise" button beside "Quiz me" gives a PDF's main sections (4–8 sections, 2–4 key points each, with the pages they came from). New `summary` module, using the LLM seam like quiz. Made once on first request and saved (`summaries` table, one per document, deleted with it and purged with it after 7 days); later requests make no LLM call. Long PDFs: the largest dev PDF is about 7,100 words (≈9.5k tokens), over Groq's free per-minute limit for one call, so pages are grouped into parts of at most 2,500 words, each part summarised, and a merge call joins the parts when there is more than one (at most 4 calls, about 14k tokens for the largest PDF). Grounding is checked by page numbers only (a section citing no real page is dropped); no LLM grounding check, to save tokens. Summary tokens count toward the class's 160k daily budget but not the student's 3 quizzes a day (owner's choice). Risk: many first-time summaries in one day could use much of the class budget; watch it in the pilot. Search (the T09 debug view) is removed from the UI and API; `retrieval.search` stays because the eval harness uses it. Agent-written at the owner's request. |

## 7. Free-tier constraints (checked Sept 2026, recheck before relying)

- Groq free (GPT-OSS models): 30 req/min, 1,000 req/day, 8,000 tokens/min, 200k tokens/day. Llama 3.3 70B: 12k tokens/min, 100k/day. Limits are per organization.
- Render free: web service sleeps after 15 idle minutes (about 1 minute to wake), 750 instance hours/month, no background workers or cron, ephemeral disk.
- Neon free: 0.5 GB storage, 100 compute-hours/month, compute suspends after 5 idle minutes, pgvector available, 10 branches per project.

**Token math (T10 measured generation; T13 replaces the grounding estimate):** 3.0k-4.7k tokens to generate a quiz (T10) + about 3-4k for one batched grounding check = about 8k per quiz. A 200k daily cap is roughly 25 quizzes a day across all users, about 2 per student, and eval runs draw from the same cap.

**Consequences:** send only retrieved chunks to the LLM (never a whole deck); per-user daily limits; delete old data; tell users about the cold start.

## 8. Definition of done (v1)

All four must hold:
1. 5 real PDFs uploaded, 50 generated questions reviewed by hand: at least 85% correct and answerable from the cited page.
2. Upload to quiz in under about 60 seconds for a 20-page PDF.
3. 3 classmates finish a quiz unaided and give feedback.
4. Deployed at a URL.

## 9. Tickets

Status: APPROVED. Published as files. Tracker: local files. Hand-owned tickets are `ready-for-human`; the rest are `ready-for-agent`.

| ID | Title | Blocked by | Owner | Est. hrs |
|---|---|---|---|---|
| 01 | Dev machine setup | none | You | 2 |
| 02 | Repo skeleton and conventions | 01 | You | 3 |
| 03 | Walking skeleton (React -> FastAPI -> Postgres) | 02 | Agent | 4 |
| 04 | Deploy the skeleton (Render + Neon) | 03 | Agent | 3 |
| 05 | Spike: embedding runtime | 04 | You | 3 |
| 06 | Invite-code signup + login | 03 | Agent | 5 |
| 07 | Upload PDF -> per-page text -> library | 06 | You (parse) + Agent (UI) | 6 |
| 08 | Ingest: chunk -> embed -> pgvector, with status | 05, 07 | You | 8 |
| 09 | Retrieve: top-k chunks with page numbers | 08 | You | 5 |
| 10 | Generate 10 MCQs end-to-end (Medium) | 09 | You | 8 |
| 11 | Difficulty levels: rubrics, tags, picker | 10 | You | 5 |
| 12 | Take quiz: answer, score, explanation, history | 10 | Agent | 5 |
| 13 | Grounding check on each MCQ | 10 | You | 6 |
| 14 | Eval harness: golden PDFs, automated scores | 11, 13 | You | 8 |
| 15 | Quality gate: review 50 questions, tune to 85% | 14 | You | 6 |
| 16 | Limits for 11 users: daily cap, 7-day delete, notice | 12 | Agent | 4 |
| 17 | Pilot with 3 classmates + go/no-go | 15, 16, 18, 19 | You | 5 |
| 18 | Modules: group PDFs, quiz one PDF or the whole module | 13 | You + Agent | 6 |
| 19 | Redesign the frontend from the HCI course's principles | 18 | Agent | 6 |

Critical path: 01 -> 02 -> 03 -> 04 -> 05 -> 08 -> 09 -> 10 -> 13 -> 14 -> 15 -> 17.
Work the frontier: start any ticket whose blockers are all done.

## 10. Timeline

About 86 estimated hours at 10 hrs/week is roughly 8.5 weeks, plus buffer. Estimates are guesses: recalibrate after T01 to T05.

| Weeks | Tickets |
|---|---|
| 1-2 | 01-06 |
| 3-4 | 07-09 |
| 5-7 | 10-13 |
| 7-9 | 14-17 |
| 10 | Buffer |

## 11. Risks and open items

| Risk / open item | Handled in |
|---|---|
| Homebrew unusable on Intel Mac | Closed 2026-10-19: development moved to an Ubuntu laptop |
| macOS 12 needs extra steps (uv, Node 22, older VS Code) | Closed 2026-10-19: development moved to an Ubuntu laptop |
| Embedding stack may not install locally | Closed by T05: fastembed installs on Python 3.12 (laptop and Render) |
| Embedding model may not fit Render free RAM | Closed by T05: 343 MB peak of 512 MB. Remaining: embedding is slow on Render (about 30-45 s per 20-page PDF); T10 measures upload-to-quiz |
| Chunk size and overlap unknown | T08/T09, decided by retrieval hit rate |
| PDF extraction quality on slide-exported PDFs; most sampled lecture PDFs are scans with no text (found in T05) | Closed by T07: the HCI decks are text-based and pypdf reads them correctly |
| Ingest time for 150-page PDFs (page limit raised in T07) | T08 measured: laptop 89 pages in 22 s; Render 46 pages in about 30 s (so a 150-page deck may take about 1.5-2 min). T10 measures upload-to-quiz |
| The model downloads from Hugging Face on first use after every Render restart; a stalled download keeps the job `processing` (and blocks later jobs) until the server restarts (found in T08) | Watch on Render; if it happens, add a download timeout or bake the model into the build |
| Which Groq model gives valid JSON and best quality | T10 (comparison) |
| Free-tier daily token cap is small (about 25 quizzes/day) | T10/T13 measure tokens, T16 sets allowances |
| Neon 0.5 GB storage cap | T16 (7-day delete) |
| Render cold start: measured 38.8 s for the first `/health` after an overnight idle, 0.85 s warm (T04, 2026-10-20; includes Neon compute resume) | T04 (landing note), T17 (feedback) |
| No self-service password reset in v1 (found in T06): the owner resets passwords manually against the database | Open: add an owner `set-password` CLI command if classmates need it |
| Lecture PDFs are copyrighted | Golden files git-ignored; notice at upload (T16) |
| An unexpected server error (HTTP 500) reaches the browser without CORS headers, so the page says "Could not reach the server" and hides the real cause (found in T10) | Open: return a JSON 500 with CORS headers and a "Something went wrong on the server" message |
| Production migrations are easy to run against the wrong database (T10: 0006 first ran on dev only) | Open: before every production migration, check that `alembic current` prints the expected old revision |

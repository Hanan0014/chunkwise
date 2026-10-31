# Chunkwise: v1 Backlog

One file, all 19 items, in build order. Each item names its **Blocked by**: don't start an item until every item it's blocked by has passed its **Test gate**. Full context lives in `plan.md` (scope, decisions, timeline) and `CLAUDE.md` (working agreement). Detailed step-by-step versions of these same items are in `.scratch/chunkwise-v1/issues/`; this file is the reviewable, one-glance backlog.

**Rule:** an item is not done when the code is written — it's done when its Test gate passes. Don't start the next item until then.

## Status

| # | Name | Owner | Est. hrs | Blocked by |
|---|---|---|---|---|
| 01 | Dev machine setup | You | 2 | — |
| 02 | Repo skeleton and conventions | You | 3 | 01 |
| 03 | Walking skeleton (done) | Agent | 4 | 02 |
| 04 | Deploy the skeleton | Agent | 3 | 03 |
| 05 | Spike: embedding runtime | You | 3 | 04 |
| 06 | Invite-code signup and login | Agent | 5 | 03 |
| 07 | Upload PDF, per-page text, library | You (parsing) + Agent (UI) | 6 | 06 |
| 08 | Ingest: chunk, embed, store | You | 8 | 05, 07 |
| 09 | Retrieve: top-k chunks with page numbers | You | 5 | 08 |
| 10 | Generate 10 MCQs end to end | You | 8 | 09 |
| 11 | Difficulty levels | You | 5 | 10 |
| 12 | Take a quiz | Agent | 5 | 10 |
| 13 | Grounding check | You | 6 | 10 |
| 14 | Eval harness | You | 8 | 11, 13 |
| 15 | Quality gate | You | 6 | 14 |
| 16 | Limits for 11 users | Agent | 4 | 12 |
| 17 | Pilot with 3 classmates | You | 5 | 15, 16, 18, 19 |
| 18 | Modules: group PDFs, quiz one PDF or the whole module (added 2026-10-30) | You + Agent | 6 | 13 |
| 19 | Redesign the frontend from the HCI course's principles (added 2026-10-31) | Agent | 6 | 18 |

**Total: about 98 hours** (86 planned + 6 for ticket 18 + 6 for ticket 19).

---

## 01 — Dev machine setup
**Owner:** You  **Estimate:** about 2 hours  **Blocked by:** None — can start immediately

**Description (what it's for)**
Prepare the borrowed 2017 Intel Mac (8 GB RAM) so the backend, frontend and tests can run, and create the accounts later tickets need (GitHub, Neon, Render, Groq).

**Constraints**
- No Homebrew: its installer aborts on Intel Macs, and Intel loses new binary packages from Sept 2026
- No Docker, no local Postgres, no Redis: use Neon branches `dev` and `test` instead
- Python pinned to 3.12: PyTorch's last macOS-Intel wheels stop there
- Free tiers only, $0 budget

**Acceptance criteria**
- [x] Environment check script passes with nothing MISSING
- [x] Python is 3.12.x, not newer
- [x] Homebrew is not installed or not used
- [x] GitHub, Neon (with dev and test branches, vector extension enabled), Render and Groq accounts exist
- [x] No secret is tracked by git
- [x] macOS version, RAM and free disk are recorded

**Test gate — must pass before starting the next item**
Run `bash scripts/check-env.sh`: every tool shows OK. Then `git status` in the repo shows no `.env` file and no PDF under `backend/evals/golden/`.

---

## 02 — Repo skeleton and conventions
**Owner:** You  **Estimate:** about 3 hours  **Blocked by:** 01 Dev machine setup

**Description (what it's for)**
Get the starter repo running on the dev machine and pushed to a private GitHub repo, with local
and CI quality checks working before any feature code exists: a linter, a test runner,
pre-commit hooks, and a GitHub Actions workflow.

**Constraints**
- Folder layout must match `docs/ARCHITECTURE.md`
- `CLAUDE.md` rules apply to every ticket from here on
- No feature code in this ticket
- CI checks only what exists today (backend lint + test); a frontend job is added once ticket 03 creates the frontend, not now

**Acceptance criteria**
- [x] Private repo pushed to GitHub
- [x] A dummy env file and a dummy PDF in the golden folder do not appear in git status
- [x] Linter passes locally
- [x] `pre-commit run --all-files` passes with no manual fixes needed
- [x] GitHub Actions CI is green on the pushed branch
- [x] Any disagreement with ARCHITECTURE.md is recorded in the plan's decisions log

**Test gate — must pass before starting the next item**
`uv run ruff check .` exits 0. `uv run pytest` exits 0 (zero tests collected is fine).
`pre-commit run --all-files` passes. The GitHub Actions run on the pushed branch is green.
Clone the repo fresh into a temp folder and confirm no secrets or PDFs are present.

---

## 03 — Walking skeleton
**Owner:** Agent  **Estimate:** about 4 hours  **Blocked by:** 02 Repo skeleton and conventions

**Description (what it's for)**
A thin path through every layer: a React page calls the FastAPI backend, which checks the database, and the page shows 'API ok / DB ok'. Nothing else.

**Constraints**
- One trivial migration only, applied to the Neon `dev` branch
- No business logic — this ticket proves wiring, not features

**Acceptance criteria**
- [x] Health test passes automatically
- [x] Page shows API ok and DB ok when run locally
- [x] Vector extension enabled on dev and test branches
- [x] No secrets committed
- [ ] Diff contains nothing beyond this ticket

**Test gate — must pass before starting the next item**
Automated: the health-check test suite passes. Manual: load the local frontend page and see both 'API ok' and 'DB ok'.

---

## 04 — Deploy the skeleton
**Owner:** Agent  **Estimate:** about 3 hours  **Blocked by:** 03 Walking skeleton

**Description (what it's for)**
The same skeleton live on the internet: API on Render free, database on Neon, frontend as a static site — proving the free stack works before features depend on it.

**Constraints**
- Secrets set only in Render/Neon dashboards, never in git
- Render free cold-starts after 15 idle minutes; this must be visible to the user, not hidden

**Acceptance criteria**
- [x] Public page works from another device (a phone)
- [x] Secrets exist only in dashboards
- [x] Cold-start time measured and recorded in plan.md's risk table
- [x] Deploy steps written in the README

**Test gate — must pass before starting the next item**
From a phone on mobile data, open the public frontend URL after 20+ minutes idle and confirm it recovers and shows API ok / DB ok within about a minute.

---

## 05 — Spike: embedding runtime
**Owner:** You  **Estimate:** about 3 hours  **Blocked by:** 04 Deploy the skeleton

**Description (what it's for)**
Decide how text embeddings run in dev (Ubuntu laptop since 2026-10-19) and in production, with evidence, since Render free has little RAM.

**Constraints**
- Time-boxed to 3 hours
- A documented 'this option does not work here' is a valid, useful result
- Must fix a vector size, since ingest (item 8) depends on it

**Acceptance criteria**
- [x] Decision logged with timing and memory numbers from both the dev laptop and Render
- [x] Vector size fixed
- [x] Dev/prod behaviour gap written down if one exists
- [x] Python still 3.12

**Test gate — must pass before starting the next item**
A 20-chunk sample embeds successfully with the chosen model on both the dev laptop and the deployed Render service, with time and peak memory recorded for each.

---

## 06 — Invite-code signup and login
**Owner:** Agent  **Estimate:** about 5 hours  **Blocked by:** 03 Walking skeleton

**Description (what it's for)**
A student signs up with an invite code, logs in, stays logged in, and every non-public endpoint rejects anonymous calls. Built as the `accounts` module: a small interface hiding hashing and tokens.

**Constraints**
- Passwords stored hashed, never plain
- Invite codes have a use limit
- No password or token ever appears in logs

**Acceptance criteria**
- [x] Passwords are stored hashed
- [x] Tokens expire
- [x] Invite codes have use limits
- [x] No password or token appears in logs

**Test gate — must pass before starting the next item**
Automated tests pass for: bad code, used-up code, duplicate email, wrong password, expired token, and the happy path. Manual: an anonymous call to a protected route is rejected.

---

## 07 — Upload PDF, per-page text, library
**Owner:** You (parsing) + Agent (UI)  **Estimate:** about 6 hours  **Blocked by:** 06 Invite-code signup and login

**Description (what it's for)**
A signed-in student uploads a PDF and sees it in their library with page count and status. Only text-based PDFs up to 20 pages and 10 MB are accepted.

**Constraints**
- Scanned PDFs rejected with a clear message, not silently accepted
- Each student sees only their own documents
- Test PDFs kept out of git (private golden folder)

**Acceptance criteria**
- [ ] Only the owner can see a document
- [ ] Scanned, oversized and over-length files are rejected with clear messages
- [ ] Extracted text per page matches the source on 3 real test PDFs
- [ ] Parser choice recorded with evidence

**Test gate — must pass before starting the next item**
Automated: a test proves user A cannot read user B's document; scanned/oversized/21-page samples are rejected. Manual: 3 real PDFs (notes, slide deck, table-heavy) upload successfully and appear correctly in the library.

---

## 08 — Ingest: chunk, embed, store
**Owner:** You  **Estimate:** about 8 hours  **Blocked by:** 05 Spike: embedding runtime, 07 Upload PDF, per-page text, library

**Description (what it's for)**
After upload, background processing (inside the API process) splits pages into page-aware chunks, embeds them, and stores the vectors. The library shows status: queued, processing, ready or failed.

**Constraints**
- Must be idempotent — re-running ingestion is safe
- A killed/restarted server must not leave a job stuck in 'processing'
- Vector size must match item 5's decision

**Acceptance criteria**
- [ ] Ingestion is idempotent
- [ ] Failures are visible with a reason
- [ ] Vector size matches the spike's decision
- [ ] Ingest time for a 20-page PDF measured and recorded (initial target: under about 30 seconds)

**Test gate — must pass before starting the next item**
Automated tests pass with the fake embedder (page numbers kept, idempotent, failure has a reason). Manual: a real 20-page PDF ingests on the deployed stack under the target time; killing and restarting the server mid-ingest does not leave a stuck status.

---

## 09 — Retrieve: top-k chunks with page numbers
**Owner:** You  **Estimate:** about 5 hours  **Blocked by:** 08 Ingest: chunk, embed, store

**Description (what it's for)**
Given a document and a query, return the best-matching chunks with their page numbers, measured against hand-written question-to-page pairs.

**Constraints**
- Only the owner's documents are searchable
- Chunk-size choice must be backed by a measured comparison, not guessed

**Acceptance criteria**
- [ ] Hit rate in the top 5 is measured and recorded (initial target 80%, adjust with evidence)
- [ ] Only the owner's documents are searchable
- [ ] Chunk-size decision logged with the comparison numbers

**Test gate — must pass before starting the next item**
Run the 20 question-to-page pairs through retrieval and confirm the recorded hit rate meets the target; a test proves cross-owner search returns nothing.

---

## 10 — Generate 10 MCQs end to end
**Owner:** You  **Estimate:** about 8 hours  **Blocked by:** 09 Retrieve: top-k chunks with page numbers

**Description (what it's for)**
For a ready document, produce 10 valid MCQs at Medium level using Groq: pick sections spread across the document, retrieve chunks, request structured output, validate, retry on failure, store the quiz.

**Constraints**
- Every LLM call stays under about 4k tokens (Groq free-tier token caps)
- Retries are bounded, including on rate-limit responses
- Questions must cite pages spread across the document, not one page

**Acceptance criteria**
- [ ] 10 valid questions produced on each of the 3 test PDFs
- [ ] Tokens per quiz recorded
- [ ] No call exceeds about 4k tokens
- [ ] Retries are bounded
- [ ] Tests pass offline (fake LLM adapter)

**Test gate — must pass before starting the next item**
Offline test suite passes with the fake adapter (malformed-output rejection, retry cap). Live run: 3 real PDFs each produce 10 valid MCQs citing spread-out pages; time and tokens per quiz are logged.

---

## 11 — Difficulty levels
**Owner:** You  **Estimate:** about 5 hours  **Blocked by:** 10 Generate 10 MCQs end to end

**Description (what it's for)**
The student picks Easy, Medium or Hard. Each level has a written rubric, and every stored question records its level.

**Constraints**
- Rubrics must be written before implementation, not inferred after
- Easy = recall/recognize; Medium = understand/apply; Hard = analyze/evaluate (master's-level)

**Acceptance criteria**
- [ ] Rubrics written in the plan or repo docs
- [ ] Every stored question has a level
- [ ] Manual comparison notes recorded

**Test gate — must pass before starting the next item**
Automated: every question returned by generation carries the requested level. Manual: generate all 3 levels for one PDF, read 5 questions per level, and confirm Hard is visibly harder than Easy.

---

## 12 — Take a quiz
**Owner:** Agent  **Estimate:** about 5 hours  **Blocked by:** 10 Generate 10 MCQs end to end

**Description (what it's for)**
A student answers a quiz, sees the score with explanations and source pages, and can see past attempts.

**Constraints**
- One student must never see another's attempts

**Acceptance criteria**
- [ ] Scoring covers all-correct, all-wrong, partial and unanswered cases
- [ ] Results show explanation and source page per question
- [ ] History lists only the caller's own attempts

**Test gate — must pass before starting the next item**
Automated scoring tests pass for the 4 cases above. Manual: log in as two different students and confirm neither can see the other's history.

---

## 13 — Grounding check
**Owner:** You  **Estimate:** about 6 hours  **Blocked by:** 10 Generate 10 MCQs end to end

**Description (what it's for)**
After generation, a second pass checks each question against its cited source text and drops or replaces unsupported ones, in one batched call to keep tokens down.

**Constraints**
- All 10 questions checked in a single call, not one call each
- Extra calls per quiz capped
- A quiz may ship with fewer than 10 questions rather than an unsupported one

**Acceptance criteria**
- [ ] Unsupported questions never reach the student
- [ ] Extra calls per quiz are capped
- [ ] Agreement with hand labels recorded
- [ ] Tokens per quiz including the check recorded

**Test gate — must pass before starting the next item**
Automated tests with the fake LLM cover supported, unsupported and malformed check output. Manual: compare the check's verdicts against 10 hand-labelled questions and record the agreement rate.

---

## 14 — Eval harness
**Owner:** You  **Estimate:** about 8 hours  **Blocked by:** 11 Difficulty levels, 13 Grounding check

**Description (what it's for)**
One command runs the whole pipeline on 5 golden PDFs and prints a report: retrieval hit rate, valid-question rate, grounded rate, level-tag presence, tokens used.

**Constraints**
- A full real run must stay around 60k tokens or less
- Unchanged inputs must reuse cached model outputs on re-run
- Golden PDFs stay out of git

**Acceptance criteria**
- [ ] One command runs the eval
- [ ] Full real run is around 60k tokens or less
- [ ] Cached re-run is nearly free
- [ ] Baseline recorded and enforced (a worse prompt makes the run fail)

**Test gate — must pass before starting the next item**
Run the harness twice: the first real run produces a report within the token budget; the second (unchanged inputs) uses near-zero tokens. Deliberately worsen a prompt and confirm the run fails against the baseline.

---

## 15 — Quality gate
**Owner:** You  **Estimate:** about 6 hours  **Blocked by:** 14 Eval harness

**Description (what it's for)**
The human check that matters most: read 50 generated questions across the 5 golden PDFs and judge each for correctness, groundedness and level, tuning until at least 85% pass.

**Constraints**
- Up to 3 tuning rounds; if still under 85%, the decision to lower the bar or narrow scope must be logged, not made silently

**Acceptance criteria**
- [ ] At least 85% of the final 50 questions pass
- [ ] Failure analysis kept
- [ ] Eval baseline updated to the tuned values

**Test gate — must pass before starting the next item**
Score the final 50-question sample by hand: correct, answerable from the cited page, right level. Pass rate is at least 85%, or the fallback decision is logged.

---

## 16 — Limits for 11 users
**Owner:** Agent  **Estimate:** about 4 hours  **Blocked by:** 12 Take a quiz

**Description (what it's for)**
Protect the free tiers and the small database: a per-user daily quiz allowance (derived from measured tokens per quiz), a global daily cap with a friendly message, 7-day auto-deletion, and a third-party-processing notice.

**Constraints**
- Allowance must be computed from measured tokens per quiz (items 10, 13), not guessed
- Neon free tier caps storage at 0.5 GB — retention is required, not optional

**Acceptance criteria**
- [ ] Per-user and global limits enforced
- [ ] Data older than 7 days is removed
- [ ] Notice shown at sign-up and upload
- [ ] Allowance math recorded

**Test gate — must pass before starting the next item**
Automated tests pass for: allowed, over-user-limit, over-global-cap, new-day-reset. Manual: back-dated test rows older than 7 days are removed on a run, while recent rows are kept.

---

## 17 — Pilot with 3 classmates
**Owner:** You  **Estimate:** about 5 hours  **Blocked by:** 15 Quality gate, 16 Limits for 11 users, 18 Modules, 19 UI redesign

**Description (what it's for)**
Invite 3 classmates, watch them use the product, fix what blocks them, then check every v1 done-criterion in plan.md with evidence.

**Constraints**
- Fix only the top 3 blockers observed — this is not a general bug-fixing pass

**Acceptance criteria**
- [ ] All 4 done-criteria in plan.md checked with evidence
- [ ] 3 classmates completed a quiz unaided
- [ ] Go/no-go decision recorded

**Test gate — must pass before starting the next item**
All 4 v1 done-criteria from plan.md section 8 are checked off with concrete evidence (numbers, screenshots or links), and the go/no-go decision is written down.

---

## 18 — Modules: group PDFs, quiz one PDF or the whole module
**Owner:** You + Agent  **Estimate:** about 6 hours  **Blocked by:** 13 Grounding check

**Description (what it's for)**
Added 2026-10-30 at the owner's request. A student groups a module's lecture PDFs (for example "HCI") and generates a quiz from one PDF, as before, or from all ready PDFs in the module, to test the whole module.

**Constraints**
- Same token budget as one PDF: 10 questions in 2 calls, each under about 4k tokens
- Built after the grounding check, because a quiz across many PDFs gives the model more room to drift outside the slides

**Acceptance criteria**
- [ ] Only the owner can see or use a module
- [ ] A quiz from one PDF still works as before
- [ ] A module quiz covers every ready PDF in the module
- [ ] Every module-quiz question names its PDF and page
- [ ] No call exceeds about 4k tokens; tokens per module quiz recorded

**Test gate — must pass before starting the next item**
Automated tests pass for owner-only modules and for a 3-PDF module quiz citing all 3 PDFs. Manual: create a module, upload two PDFs into it, generate a module quiz on the live site.

---

## 19 — Redesign the frontend from the HCI course's principles
**Owner:** Agent  **Estimate:** about 6 hours  **Blocked by:** 18 Modules

**Description (what it's for)**
Added 2026-10-31 at the owner's request. Turn the HCI lecture slides into a UI-design skill, audit the screens against it, and rebuild the frontend as a calm, responsive study app (light and dark) without changing behaviour.

**Constraints**
- The skill paraphrases principles; no lecture text is copied into git
- No behaviour change: every existing flow keeps working

**Acceptance criteria**
- [ ] Skill written from all 11 lecture PDFs, in our own words
- [ ] Every audit problem fixed or explicitly deferred
- [ ] Works at 360, 768 and 1280 px without horizontal scrolling
- [ ] Light and dark mode; text contrast meets WCAG AA
- [ ] No behaviour change: every existing flow still works

**Test gate — must pass before starting the next item**
Screenshots at 360, 768 and 1280 px in light and dark mode; a keyboard-only run through upload, quiz and results; backend tests pass and the frontend builds.

---

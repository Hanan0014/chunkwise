# Chunkwise

A study app that turns lecture PDFs into multiple-choice quizzes, where every answer is checked against the page it cites, so students practise on questions they can trust.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-009688) ![React and TypeScript](https://img.shields.io/badge/React%20%2B%20TypeScript-61DAFB) ![Postgres + pgvector](https://img.shields.io/badge/Postgres-pgvector-336791) ![Groq](https://img.shields.io/badge/LLM-Groq-F55036)

Built to learn AI engineering by shipping a real system. Version 1 is private: the owner and about 10 classmates, invite-only, on free tiers ($0). Live at https://chunkwise-51xy.onrender.com (an invite code is needed; the first request after a quiet spell takes about 40 seconds while the free server wakes up).

## Contents
- [What it does](#what-it-does)
- [Why it helps](#why-it-helps)
- [Quick start](#quick-start)
- [How it works](#how-it-works)
- [The AI parts](#the-ai-parts)
- [Key decisions](#key-decisions)
- [Evaluation](#evaluation)
- [Security and privacy](#security-and-privacy)
- [Testing](#testing)
- [Deploy](#deploy)
- [Project structure](#project-structure)
- [Limitations and next steps](#limitations-and-next-steps)
- [How AI was used to build it](#how-ai-was-used-to-build-it)

## What it does
A student uploads lecture slides and practises on them:

- **Quiz from a PDF.** 10 questions, 4 options, one correct answer, a one-line explanation and the source page.
- **Easy, Medium or Hard.** Recall, then understand and apply, then analyse and evaluate. The rubrics are in [docs/DIFFICULTY.md](docs/DIFFICULTY.md).
- **Grounded questions only.** A second check drops any question its cited page does not support, and replaces it once.
- **Modules.** Group a module's lecture PDFs and get one quiz across all of them.
- **Summaries.** The main sections of a PDF, 2 to 4 key points each, with the pages they came from.
- **Real scores.** Answers are checked on the server and the correct answers reach the browser only after submitting. Every attempt is kept in Results.
- **Library.** Drag to reorder PDFs, delete them, light and dark mode, and layouts for phone, tablet and laptop.
- **Fair use of a free AI.** Each student gets 3 quizzes a day, and the class shares a daily token budget.

## Why it helps
Students often revise by rereading slides, which feels productive but tests nothing. Practice questions work better, but questions written by an AI can be wrong or invented, and a student cannot tell. Chunkwise ties every question to a page and checks that page supports the answer, so a doubtful student can open the slide and see for themselves.

| Student problem | How Chunkwise helps |
|---|---|
| No practice questions for most lectures | A quiz from any text-based lecture PDF |
| AI questions can be wrong | Each answer is checked against its cited page; unsupported questions are dropped |
| Hard to know where an answer came from | Every question and summary point names its page |
| Revising a whole module at once | One quiz across all the module's PDFs |
| Too much to reread before an exam | A summary of the main sections, with pages |

These are the intended benefits. A pilot with 3 classmates is the next step, so none of this has been measured with real students yet.

## Quick start
You need Python 3.12 with [uv](https://docs.astral.sh/uv/), Node.js 22 (via nvm), a free [Neon](https://neon.tech) Postgres project and a free [Groq](https://console.groq.com) API key. Full machine setup is in [SETUP.md](SETUP.md). There is no Docker and no local database on purpose.

1. **Database.** In Neon, create branches `dev` and `test`, and in each branch's SQL editor run `CREATE EXTENSION IF NOT EXISTS vector;`.
2. **Settings.** Copy `backend/.env.example` to `backend/.env` and fill it in: the `dev` branch's pooled and direct connection strings, `GROQ_API_KEY`, and a `JWT_SECRET` made with:
   ```
   python3 -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
3. **Backend.**
   ```
   cd backend
   uv sync --extra dev
   uv run alembic upgrade head
   uv run python -m app.accounts.cli create-invite --uses 10
   uv run uvicorn app.main:app --reload
   ```
4. **Frontend**, in a second terminal:
   ```
   cd frontend
   npm install
   npm run dev
   ```
5. Open http://127.0.0.1:5173, sign up with the invite code, and upload a PDF.

Other commands: `uv run python -m app.accounts.cli list-invites` lists invite codes. The API documentation is at http://127.0.0.1:8000/docs while the backend runs.

## How it works

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS |
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy 2, Alembic |
| Database | Neon Postgres with pgvector |
| PDF text | pypdf |
| Embeddings | `BAAI/bge-small-en-v1.5` (384 dimensions) through fastembed (ONNX) |
| LLM | `openai/gpt-oss-120b` on Groq, `reasoning_effort: low` |
| Accounts | Argon2id passwords, JWT sign-in tokens |
| Hosting | Render (API and static site) and Neon, free tiers |
| Tests | pytest, Ruff, pre-commit, GitHub Actions |

```
Upload   PDF -> text per page -> chunks (200 words, never across a page) -> embeddings -> Postgres
Quiz     10 chunks spread across the PDF -> 2 LLM calls of 5 questions -> validate
           -> grounding check -> replace dropped questions once -> save
Take     answer -> score on the server -> explanations and source pages -> Results
Summary  page text in parts -> LLM -> merge -> drop sections citing unknown pages -> save
```

The backend is split into modules, each with a small interface: `accounts`, `ingest`, `retrieval`, `quiz`, `summary` and `limits`. The HTTP routes in `web` only translate requests into module calls. The LLM and the embedder are passed into modules as parameters, each with a real and a fake adapter, so tests run offline. The design is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

**Background work.** Render's free tier has no worker, so an upload is processed inside the API after the reply is sent, one at a time so two embeddings never share the 512 MB of memory. The status (queued, processing, ready or failed) is kept in Postgres. Jobs cut short by a restart are marked failed, and processing a document again replaces its chunks, so it is safe to retry.

## The AI parts

**Chunking and embeddings.** Each page is split into windows of at most 200 words with 40 words of overlap. A chunk never crosses a page, so each chunk has exactly one page number to cite. 200 words is about 270 tokens, under the embedding model's 512-token limit. Pages with no text, such as picture-only slides, are skipped.

**Choosing chunks for a quiz.** A quiz should cover the whole lecture, not the part closest to one question, so it takes 10 chunks evenly spaced from the first page to the last and skips chunks under 30 words, such as title slides. A module quiz takes chunks from each PDF in turn.

**Generating questions.** The 10 chunks are split into 2 calls of 5, so each call stays under about 4,000 tokens. The model replies in JSON. A question is kept only if it has 4 different options, exactly one correct, a one-line explanation, and a source page that was in that call. Each call asks for one spare question, which is cheaper than a retry when one is rejected. Options are shuffled afterwards, because models tend to put the right answer first.

**Grounding check.** A second call reads each group of 5 questions with the text of their cited pages. A question is supported when the correct option is stated in, or follows directly from, that text, no other option is also correct, and nothing beyond the text is needed. Unsupported questions are dropped and replaced once. A quiz may have 5 to 9 questions, and says so; with fewer than 5 it fails rather than show unchecked questions.

**Summaries.** Pages are grouped into parts of at most 2,500 words, each part is summarised, and a final call merges the parts. A section that cites a page the PDF doesn't have is dropped. A summary is made once and saved, so opening it again costs nothing.

| Guardrail | How |
|---|---|
| Strict output | JSON replies checked in code; malformed replies retried up to 3 times |
| Cited pages are real | A question or summary section must cite a page that was given to the model |
| Grounded answers | A separate check against the cited page's text; unsupported questions dropped |
| Least data | Only the chosen chunks or page text are sent, never a whole PDF or any account details |
| Rate limits | Groq's "try again in" time is respected, at most 30 seconds, up to 3 times |
| Cost cap | 3 quizzes per student a day, and new quizzes stop for everyone after 160,000 tokens a day |
| Hidden answers | Correct answers and explanations are not sent to the browser until the quiz is submitted |

## Key decisions
The full log, with measurements, is in [plan.md](plan.md).

| Decision | Why | Trade-off |
|---|---|---|
| fastembed (ONNX) instead of PyTorch | 343 MB peak against 750 MB, inside Render's 512 MB; runs on the server, so slide text stays private | Slow on the free server: about 14.5 s per 20 chunks |
| `bge-small-en-v1.5` | Better retrieval than MiniLM; free, unlike Voyage, which allowed 3 requests a minute without a card | 384 dimensions, English only |
| 200-word chunks with 40 overlap | 20 of 20 test questions found their page in the top 5, against 19 of 20 for 100-word chunks | Questions written by someone who had read the slides, so likely optimistic |
| Exact vector search, no HNSW index | A filtered index search could return fewer than k chunks; ranking about 160 chunks exactly takes 0.07–0.34 s | Would need an index at a much larger scale |
| `gpt-oss-120b` over `gpt-oss-20b` | Both gave 10 valid questions on 3 test PDFs; 120b wrote more understand-and-apply questions at about the same token cost | One provider, no fallback |
| `reasoning_effort: low` | Cut one reply from 1,284 to 401 tokens, since hidden reasoning counts as output | Less reasoning on hard questions |
| 2 calls of 5, grounding per group | Keeps every call under about 4,000 tokens and Groq's 8,000 tokens a minute | More calls than one large one |
| Store page text, not PDFs | Render's disk is wiped on restart, and Neon free has 0.5 GB | The original file cannot be downloaded again |
| Delete everything after 7 days | Fits Neon's storage limit and keeps lecture material for the shortest time | Students must upload again after a week |
| Two seams only: LLM and embedder | They are what actually varies (real and fake); everything else is called directly | Changing the database or PDF library means editing in place |
| No Docker, no Redis, no gateway | Free tiers and a small class do not need them | Those wait for version 2 |

## Evaluation
One command runs the app's own modules on 5 golden lecture PDFs from 2 subjects (the PDFs stay private and git-ignored; their pages, size and SHA-256 are in `backend/evals/golden_manifest.json`):

```
cd backend
uv run python evals/run.py                     # real models; fails if worse than the baseline
uv run python evals/run.py --fake              # fake LLM and embedder: checks the plumbing only
uv run python evals/run.py --update-baseline   # record this run as the baseline
```

| Metric | Baseline |
|---|---|
| Expected page in the top 5 retrieved chunks (28 questions) | 100% |
| Expected page ranked first | 68% |
| Valid questions (proposed questions that pass validation) | 97% |
| Grounded questions (checked questions the check supports) | 96% |
| Questions per quiz | 9.8 |
| Quizzes failed | 0 |
| Tokens for a full run | 34,139 |

A run fails when a rate falls more than 5 points below the baseline or a run uses more than 60,000 tokens. Every model reply is cached by model and prompt, and the option shuffle is seeded, so an unchanged re-run spends 0 tokens.

Human checks, by the owner:
- **Quality gate:** 50 generated questions from the 5 PDFs were judged by hand, and all 50 had a correct answer that could be found on the cited page. 47 of 50 matched their difficulty level.
- **Grounding check against hand labels:** the check agreed with the owner on 9 of 10 questions. In the one disagreement the answer was in a chart, and the check reads only text.

What the evaluation does not show:
- The retrieval questions were written after reading the slides, so the retrieval scores are likely optimistic.
- Quizzes choose chunks spread across the PDF, not by search, so the retrieval scores measure search quality, not quiz quality.
- All 10 hand labels were "supported", so how often the check lets a wrong question through is not measured yet.
- The 50 questions were judged by one person, and summaries are not evaluated automatically.

## Security and privacy
- Students sign up with an invite code. Codes have a maximum number of uses, counted safely when two people sign up at once.
- Passwords are hashed with Argon2id. Sign-in tokens are JWTs that expire after 7 days.
- A sign-in error never says whether the email exists.
- Every document, quiz and attempt belongs to one student. Another student's item is reported as not found, so ids reveal nothing.
- PDFs are not kept: only the text of each page is stored. A document and everything made from it is deleted 7 days after upload.
- Sign-up and upload show a notice that PDFs are sent to Groq, a third-party AI on a free plan, and deleted after 7 days.
- Uploads must be PDFs of at most 10 MB and 150 pages. Scanned PDFs (more than half the pages without text) are refused with a clear message.
- Secrets live in `backend/.env` locally and in the Render dashboard in production, never in git.

## Testing
```
cd backend
uv run pytest            # 122 tests
uv run ruff check .
```

- **Unit tests** call each module through its interface: chunking, ingest jobs, retrieval, quiz validation, the grounding check and its replacement round, scoring, limits, modules and summaries.
- **End-to-end tests** call the API over HTTP: sign-up and sign-in, uploads, quizzes, attempts, limits, modules and summaries.
- **Fakes** for the LLM and the embedder keep tests offline, fast and free of quota.
- **Real Postgres.** Retrieval tests need pgvector, so they run on the Neon `test` branch in a throwaway schema when `TEST_DATABASE_URL` is set, and are skipped otherwise.
- **pre-commit** runs Ruff and file checks on every commit, and GitHub Actions runs lint and tests on every push and pull request.

To install the commit hooks: `uv tool install pre-commit && pre-commit install`.

## Deploy
Production uses the Neon default branch, never `dev` or `test`. Secrets go only in the Render dashboard.

1. **Neon**, once: in the default branch's SQL editor run `CREATE EXTENSION IF NOT EXISTS vector;`.
2. **Migrations**, from `backend/`, with `DATABASE_URL_UNPOOLED` set to the default branch's direct string. Check first that `uv run alembic current` prints the revision you expect, then run `uv run alembic upgrade head`. Do this before pushing code that needs the new tables.
3. **API**: Render, New, Web Service, this repo. Root directory `backend`, build `pip install .`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check path `/health`. Environment: `PYTHON_VERSION=3.12.x`, `DATABASE_URL` (the default branch's pooled string), `JWT_SECRET`, `GROQ_API_KEY` and `FRONTEND_ORIGIN`.
4. **Frontend**: Render, New, Static Site, same repo. Root directory `frontend`, build `npm install && npm run build`, publish directory `dist`. Environment: `VITE_API_URL`, the API's address with no trailing slash. Then set the site's address as the API's `FRONTEND_ORIGIN`.
5. Open `<api>/health`. It should show `{"api":"ok","database":"ok"}`.

## Project structure
```
backend/
  app/
    accounts/       invite codes, sign-up, sign-in, tokens; cli.py creates invite codes
    ingest/         PDF text, chunking, embedding, job status, modules, order and delete
    retrieval/      vector search, and chunks spread across a PDF or a module
    quiz/           prompts, rubrics, validation, grounding check, scoring, history
    summary/        summaries in parts, merging, page checks
    limits/         daily allowances, token budget, 7-day deletion
    adapters/       Groq client and embedder, the two seams
    web/            HTTP routes only
    db/             database session
  migrations/       Alembic migrations 0001 to 0012
  tests/            unit/, e2e/ and fakes/
  evals/            eval harness, golden manifest, retrieval questions, quality-gate tools
frontend/src/       React screens: sign-in, library, quiz, results, summary
docs/
  ARCHITECTURE.md   modules, interfaces and seams
  DIFFICULTY.md     the level rubrics, with examples
plan.md             scope, decisions log, constraints, risks
SETUP.md            dev machine setup
CLAUDE.md           working agreement for coding agents
.scratch/chunkwise-v1/issues/   one file per ticket
```

## Limitations and next steps
**Limitations**
- Groq's free tier allows about 17 quizzes a day for the whole class; after that, new quizzes wait until the next day.
- One AI provider with no fallback. If Groq is down, quizzes and summaries are not available.
- The grounding check reads text only, so it drops good questions built on charts or diagrams.
- Uploads are processed inside the API. A restart fails the job in progress, and the student must upload again.
- Large PDFs are slow to process on the free server: about 30 seconds for 46 pages.
- Embeddings are stored for every upload, but quizzes do not use vector search yet.
- No password reset; the owner resets passwords by hand.
- Scanned PDFs and PowerPoint files are not supported.
- A server error can appear in the browser as "Could not reach the server".

**Next steps**
- Run the pilot with 3 classmates and act on their feedback.
- Use the embeddings: ask a question about a lecture and get an answer with pages, or quiz on a chosen topic.
- Add unsupported examples to the grounding labels, and evaluate summaries.
- Move processing to a queue with a worker, and add a second AI provider.
- Add password reset, error tracking and a clear message for server errors.

## How AI was used to build it
- **Claude** helped write the plan, the architecture and the tickets, and every decision with its reason went into the decisions log in [plan.md](plan.md).
- **Claude Code** wrote most of the code at the owner's request, one ticket at a time, following [CLAUDE.md](CLAUDE.md): state assumptions, plan with a check for each step, write tests, keep the change small, and explain choices afterwards. Every change was reviewed before it was committed.
- **The owner** set the scope and limits, chose the golden PDFs, hand-labelled grounding examples, judged all 50 quality-gate questions and decided whether Hard was really harder.
- **Problems caught by review and testing**, for example: questions mentioning "the excerpt" or page numbers, fixed in the prompt (down to 1 in 30); a filtered vector index that could return fewer than k chunks, so it was removed; a quiz result showing a different answer from the one clicked, reproduced in a headless browser and fixed; and a retrieval score that measured a search quizzes no longer use.
- **Groq** runs the model inside the app.

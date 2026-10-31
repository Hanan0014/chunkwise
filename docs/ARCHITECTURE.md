# Architecture: deep modules and seams

Vocabulary follows the codebase-design skill. Use these words exactly: **module**, **interface**,
**implementation**, **seam**, **adapter**, **depth**, **leverage**, **locality**. Do not substitute
"component", "service", "API" or "boundary".

The aim: a lot of behaviour behind a small interface, placed at a clean seam, tested through that interface.

## Modules (target design, built ticket by ticket)

| Module | Interface (what a caller must know) | Hidden inside (implementation) | Built in |
|---|---|---|---|
| accounts | sign up with invite code; log in; identify the caller from a token | invite validation, password hashing, token signing and expiry | T06 |
| ingest | start ingesting an uploaded PDF; read its status | PDF parsing, page-aware chunking, embedding, storing vectors, job state | T07, T08 |
| retrieval | given a document, a query and k, return chunks with page numbers | query embedding, vector search, ordering, ownership check | T09 |
| quiz | generate a quiz for a document at a level; grade an attempt; list history | prompts, level rubrics, structured-output validation, retries, grounding check, scoring | T10 to T13 |
| summary | summarise a document into its main sections with pages; read the saved one | splitting into parts under the token limit, prompts, validation, page checks, retries, storage | T20 |
| limits | may this user do this now; purge expired data | counters, daily windows, retention | T16 |
| web | HTTP routes only | translating requests to module calls. No business logic | T03 onward |
| db | a session and migrations | connection handling | T03 |

`web` and `db` are plumbing, not deep modules. The four domain modules (accounts, ingest, retrieval, quiz)
plus limits are where depth lives.

## Seams

A seam is where behaviour can change without editing in place. Rule: **one adapter is a hypothetical seam;
two adapters is a real one.** Add a seam only when something actually varies across it.

| Seam | Adapters | Why it is real |
|---|---|---|
| LLM client (used by quiz and summary) | Groq (production), fake (tests) | The fake keeps tests offline and free of quota |
| Embedder (used by ingest and retrieval) | real model chosen in T05, fake (tests) | The fake makes tests fast and needs no model download |

Everything else has one adapter, so it gets **no seam** in v1: Postgres is used directly, the PDF parser is
called directly. If a second adapter ever appears, introduce the seam then.

## Rules
1. **Deletion test.** Imagine deleting a module. If the complexity vanishes, it was a pass-through: don't build it. If it reappears across many callers, it earns its place.
2. **The interface is the test surface.** Tests call a module's interface. If you want to test past it, the module is the wrong shape.
3. **Accept dependencies, don't create them.** Modules receive the LLM client and the embedder as parameters. They do not construct them.
4. **Return results, don't hide side effects.** Prefer functions that return a value over ones that mutate shared state.
5. **Small surface.** Fewer functions and parameters means fewer tests and simpler setup. Try to reduce the interface before adding to it.
6. **Dependency direction.** web -> modules -> adapters and db. Modules never import web. Modules call each other only through interfaces (quiz calls retrieval).
7. **Replace, don't layer.** When a module's shape is wrong, replace its tests with tests at the new interface. Don't stack wrappers.

## Folder layout

```
chunkwise/
  CLAUDE.md          working agreement
  plan.md            scope, decisions, timeline
  SETUP.md           dev machine setup
  docs/ARCHITECTURE.md
  scripts/check-env.sh
  .scratch/chunkwise-v1/issues/   tickets
  .vscode/           extension recommendations, settings
  backend/
    pyproject.toml   Python 3.12 pinned
    app/
      main.py, config.py           created in T03: wiring and settings only
      db/  accounts/  ingest/  retrieval/  quiz/  limits/
      adapters/                    llm (Groq), embedder
      web/                         thin routes
    tests/
      unit/                        per module, through its interface
      e2e/                         a few full paths over HTTP
      fakes/                       fake LLM client, fake embedder
    evals/                         harness (T14); golden/ holds private PDFs, git-ignored
  frontend/                        Vite + React + Tailwind, created in T03
```

## Design-it-twice note
Before building a module whose interface you are unsure about, sketch two very different interfaces and
compare them on depth, locality and seam placement. Pick one, and record why in the decisions log.

# 02 · Repo skeleton and conventions

Status: complete
Owner: You
Estimate: about 3 hours

## What to build
The starter repo on your machine and on GitHub (private), following the layout in ARCHITECTURE.md
and the rules in CLAUDE.md, with local and CI quality checks working before any feature code
exists: a linter, a test runner, pre-commit hooks, and a GitHub Actions workflow.

## Steps
1. Unzip the starter, open the folder in VS Code, accept the recommended extensions -> verify: no missing-extension prompts and the Python interpreter picker finds 3.12
2. Read CLAUDE.md, ARCHITECTURE.md and plan.md end to end; apply the deletion test to each planned module and write down any you would merge or drop -> verify: notes written, or an explicit 'none'
3. Initialise git, make the first commit, create a private GitHub repo, push -> verify: the repo on GitHub shows the starter files and no env files
4. Create the backend environment from the project file, then run the linter and the test runner -> verify: the linter passes and the test runner starts (no tests yet)
5. `uv tool install pre-commit`, then `pre-commit install` -> verify: `.git/hooks/pre-commit` exists; run `pre-commit run --all-files` once to see it check every file
6. Fill in every `TODO` in `.github/workflows/ci.yml` (see the file's own comments for hints), commit, push -> verify: the Actions tab on GitHub shows a run, and read any failing step's log rather than guessing
7. Deliberately break something (misformat a line, fail a test) and commit -> verify: pre-commit blocks the commit locally, and pushing anyway (`git commit --no-verify`) turns the GitHub Actions run red — then fix it and confirm both go green

## Acceptance criteria
- [x] Private repo pushed to GitHub
- [x] A dummy env file and a dummy PDF in the golden folder do not show in git status
- [x] Linter passes locally
- [x] `pre-commit run --all-files` passes with no manual fixes needed
- [x] GitHub Actions CI is green on the pushed branch
- [x] Folder structure matches ARCHITECTURE.md
- [x] Any disagreement with ARCHITECTURE.md is recorded in the decisions log (audit found none; see plan.md)

## Verification notes
- Private repository verified via GitHub CLI; local `main` matches `origin/main`. No env/PDF paths are tracked, and the dummy env/PDF paths are ignored and absent from `git status`.
- `ruff check .` passed; `pytest` started and collected zero tests (pytest exit 5, the expected no-tests-yet result; CI accepts this); pre-commit hook is installed and `pre-commit run --all-files` passed.
- Latest GitHub Actions run for the pushed `main` commit completed successfully; the preceding run failed, confirming the later green run after the fix.
- T02 tracked directories match the architecture's starter layout. `main.py`, `config.py`, and the populated frontend are explicitly deferred to T03.
- Deletion test: accounts, ingest, retrieval, quiz, and limits each encapsulate distinct domain behavior; keep them separate. Keep web and db as the documented plumbing modules. No module merges or drops proposed.

## Blocked by
- 01 · Dev machine setup

# 02 · Repo skeleton and conventions

Status: ready-for-human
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
- [ ] Private repo pushed to GitHub
- [ ] A dummy env file and a dummy PDF in the golden folder do not show in git status
- [ ] Linter passes locally
- [ ] `pre-commit run --all-files` passes with no manual fixes needed
- [ ] GitHub Actions CI is green on the pushed branch
- [ ] Folder structure matches ARCHITECTURE.md
- [ ] Any disagreement with ARCHITECTURE.md is recorded in the decisions log

## Blocked by
- 01 · Dev machine setup

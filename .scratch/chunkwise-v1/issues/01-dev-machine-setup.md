# 01 · Dev machine setup

Status: complete
Owner: You
Estimate: about 2 hours

## What to build
A dev machine that can run the backend, the frontend and the tests, plus the accounts and keys later tickets need. Follow SETUP.md. Deliberately no Homebrew and no Docker on this machine.

## Steps
1. Record machine facts (macOS version, CPU architecture, RAM, free disk) -> verify: the values are written at the bottom of this ticket, and the macOS version decides the Python and Node path
2. Install Command Line Tools and Git, set name and email, create an SSH key and add it to GitHub -> verify: Git reports a version and GitHub greets you by username over SSH
3. Install Python 3.12 (uv path or python.org path, per macOS version) -> verify: Python 3.12 runs and can create an isolated environment
4. Install Node LTS matching the macOS version -> verify: node and npm report versions
5. Install VS Code, its shell command, and the seven recommended extensions -> verify: the extension list matches the recommendations and nothing heavy is installed
6. Create GitHub, Neon, Render and Groq accounts; in Neon make branches dev and test and enable the vector extension in both; make a Groq API key kept only in an untracked local env file -> verify: the Neon SQL editor connects to both branches and git status never shows the key
7. Run the environment check script -> verify: every tool shows OK and every note is understood
8. Open Activity Monitor with VS Code and a browser running -> verify: memory pressure stays green; note the baseline

## Acceptance criteria
- [x] Environment check passes with nothing MISSING
- [x] Python is 3.12.x, not newer
- [x] Homebrew is not installed or not used
- [x] GitHub, Neon, Render and Groq accounts exist; Neon has dev and test branches with the vector extension
- [x] No secret is tracked by git
- [x] macOS version, RAM and free disk are recorded below

## Blocked by
- None (can start immediately)

## Notes (fill in)
- macOS version: 13.7
- Python path (A uv / B python.org): A
- Node version: v24.19.0
- Architecture: x86_64
- RAM: 8 GB
- Memory baseline: 174Gi
- Free disk (checked 2026-09-28): 173Gi
- Verification: environment check passed (6 OK, 0 MISSING); Python 3.12.14. Homebrew is installed but was not used for this project setup. GitHub private repo and local machine checks verified; Neon branches/vector extension and Render/Groq accounts confirmed by owner, not independently inspected.

## New dev machine (2026-10-19)
The notes above are for the borrowed Mac used for T01 to T03. Development moved to this laptop:
- OS: Ubuntu 24.04.3 LTS
- CPU: Intel Core i7-7820HQ, x86_64
- RAM: 15 GB
- Free disk (checked 2026-10-19): 391 GB
- Tools: Python 3.12.3 (uv 0.13.1), Node v22.19.0 (nvm), npm 10.9.3, git 2.43.0, VS Code 1.142.0 (snap)
- Verification: `bash scripts/check-env.sh` -> 6 OK, 0 MISSING. Docker is installed but not used by the project.

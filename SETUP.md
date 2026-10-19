# Dev machine setup

Since 2026-10-19 development runs on an Ubuntu 24.04 laptop (Intel i7, 15 GB RAM). Use the
Ubuntu section below. Sections 0 to 9 are the original steps for the borrowed 2017 Intel Mac
(8 GB RAM), kept for reference. Sections 6 to 8 (accounts, verify, project commands) apply to
both.

## Ubuntu 24.04
Docker may be installed on this laptop, but the project does not use it: Neon branches replace
a local Postgres.
```
sudo apt install git curl
git config --global user.name "Your Name"
git config --global init.defaultBranch main
git config --global user.email "you@example.com"
ssh-keygen -t ed25519 -C "you@example.com"
cat ~/.ssh/id_ed25519.pub        # paste into GitHub > Settings > SSH and GPG keys
ssh -T git@github.com
```
Python 3.12 via uv (open a new terminal after installing):
```
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.12
```
Node 22 LTS via nvm (open a new terminal after installing nvm; install command at github.com/nvm-sh/nvm):
```
nvm install 22
node -v && npm -v
```
VS Code: `sudo snap install code --classic`, then install the seven extensions from section 5.
Then do sections 6 to 8, starting with `bash scripts/check-env.sh`.

---

Original Mac steps follow. Do these in order. Ticket 01 tracks them. This setup avoids Homebrew and Docker on purpose.

## 0. Why no Homebrew, no Docker, Python 3.12
- Homebrew's macOS installer now aborts on Intel Macs, and Intel is moving to unsupported (no new binary packages) from September 2026. Use official installers.
- Docker Desktop and a local Postgres use RAM you don't have. We use Neon branches (`dev`, `test`) instead.
- PyTorch stopped publishing macOS Intel wheels after the 2.2 series, and those stop at Python 3.12. Pin Python 3.12, not newer.

## 1. Check the machine
```
sw_vers
uname -m
sysctl -n machdep.cpu.brand_string
echo "$(( $(sysctl -n hw.memsize) / 1073741824 )) GB RAM"
df -h / | tail -1
```
Write the macOS version in ticket 01.
- macOS 13.5 or newer: Path A everywhere.
- macOS 12: Python Path B, and Node 22 LTS.
- macOS 11 or older: stop and ask before installing anything.

## 2. Command Line Tools and Git
```
xcode-select --install
git --version
git config --global user.name "Your Name"
git config --global init.defaultBranch main
git config --global user.email "you@example.com"
```
If it says the software is not available, download "Command Line Tools for Xcode" for your macOS version from developer.apple.com/download/all (free Apple ID).

SSH key for GitHub:
```
ssh-keygen -t ed25519 -C "you@example.com"
pbcopy < ~/.ssh/id_ed25519.pub
```
GitHub > Settings > SSH and GPG keys > New SSH key > paste. Then test:
```
ssh -T git@github.com
```

## 3. Python 3.12
**Path A (macOS 13+): uv**
```
curl -LsSf https://astral.sh/uv/install.sh | sh
```
Open a new Terminal window, then:
```
uv --version
uv python install 3.12
```

**Path B (macOS 12): python.org**
Download the Python 3.12 macOS installer from python.org/downloads, run it, then check `python3.12 --version`.

## 4. Node
Download the LTS `.pkg` from nodejs.org.
- macOS 13.5+: Node 24 LTS.
- macOS 12: Node 22 LTS.
```
node -v
npm -v
```

## 5. VS Code and extensions
Download from code.visualstudio.com, drag to Applications. Open it, press Cmd+Shift+P, run "Shell Command: Install 'code' command in PATH". If the newest version will not launch on your macOS, download an older release from the VS Code site.
```
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension charliermarsh.ruff
code --install-extension dbaeumer.vscode-eslint
code --install-extension esbenp.prettier-vscode
code --install-extension bradlc.vscode-tailwindcss
code --install-extension tamasfe.even-better-toml
```
Seven is enough. Skip heavy extras (GitLens, Docker, Copilot Chat) on 8 GB.

## 6. Accounts (browser)
- GitHub: private repo for this project.
- Neon: one project, branches `dev` and `test`. In each branch's SQL editor run `CREATE EXTENSION IF NOT EXISTS vector;`.
- Render: sign in with GitHub.
- Groq: create an API key.

Keep secrets in `backend/.env` (ignored by git). Never paste keys into chats or screenshots.

## 7. Verify
```
bash scripts/check-env.sh
```

## 8. Project commands (after ticket 03 exists)
**Path A**
```
cd backend
uv sync --extra dev
uv run pytest
uv run ruff check .
uv run uvicorn app.main:app --reload
```
**Path B**
```
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
uvicorn app.main:app --reload
```
**Frontend**
```
cd frontend
npm install
npm run dev
```

## 9. Keeping 8 GB happy
- No Docker, no local Postgres, no Redis in v1.
- Keep at most a few browser tabs open next to VS Code.
- Run one dev server at a time when you can. Stop `uvicorn` and `npm run dev` when not testing.
- Watch Activity Monitor: if memory pressure turns yellow or red, close something.

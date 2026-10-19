#!/usr/bin/env bash
# Read-only environment check. Installs nothing.
ok=0
bad=0

check() {
  name="$1"
  cmd="$2"
  if out=$(eval "$cmd" 2>&1); then
    printf "  OK       %-8s %s\n" "$name" "$(echo "$out" | head -1)"
    ok=$((ok + 1))
  else
    printf "  MISSING  %-8s\n" "$name"
    bad=$((bad + 1))
  fi
}

echo "Machine"
if [ "$(uname -s)" = "Darwin" ]; then
  echo "  macOS  $(sw_vers -productVersion)   arch $(uname -m)"
  echo "  RAM    $(( $(sysctl -n hw.memsize) / 1073741824 )) GB   free disk $(df -h / | awk 'NR==2{print $4}')"

  major=$(sw_vers -productVersion | cut -d. -f1)
  if [ "$major" -lt 13 ]; then
    echo "  NOTE   macOS below 13: use Python Path B and Node 22 LTS (see SETUP.md)"
  fi
else
  echo "  OS     $(. /etc/os-release && echo "$PRETTY_NAME")   arch $(uname -m)"
  echo "  RAM    $(free -h | awk '/^Mem/{print $2}')   free disk $(df -h ~ | awk 'NR==2{print $4}')"
fi

echo "Tools"
check git "git --version"
check python "python3.12 --version || uv python find 3.12"
check uv "uv --version"
check node "node --version"
check npm "npm --version"
check code "code --version"

if command -v brew >/dev/null 2>&1; then
  echo "  NOTE   Homebrew is installed. This project does not use it (see SETUP.md section 0)."
fi

echo
echo "$ok OK, $bad MISSING (uv is optional on macOS 12)"
[ "$bad" -eq 0 ]

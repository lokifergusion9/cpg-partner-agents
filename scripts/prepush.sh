#!/usr/bin/env bash
# Checks to run before `git push` (read-only: it pushes nothing and changes nothing).
#   bash scripts/prepush.sh
set -u
fail=0
step() { printf '\n== %s\n' "$1"; }
bad() { echo "FAIL: $1"; fail=1; }

step "working tree is clean"
[ -z "$(git status --porcelain)" ] || { git status --short; bad "uncommitted changes"; }

step "no secret files or key-like strings in what would be pushed"
range="origin/main..HEAD"
git rev-parse origin/main >/dev/null 2>&1 || range="HEAD"
if git diff "$range" --name-only | grep -Ei '(^|/)\.env($|\.)|token.*\.json|credentials' | grep -v '\.env\.example'; then
  bad "a secret-looking file is in the push"
fi
if git diff "$range" -U0 | grep -E '^\+' | grep -E 'AIza[0-9A-Za-z_-]{20,}|gsk_[0-9A-Za-z]{20,}|mongodb\+srv://[^ ]*:[^ ]*@|tvly-[0-9A-Za-z]{10,}'; then
  bad "a key-like string is in the diff"
fi

step "commits that would be pushed"
git log --oneline "$range" | head -30

step "ruff, mypy, pytest (offline, no keys)"
uv run ruff check . || bad "ruff"
uv run ruff format --check . || bad "ruff format"
uv run mypy src || bad "mypy"
uv run pytest -q || bad "pytest"

echo
if [ "$fail" -eq 0 ]; then echo "READY to push (Render will auto-deploy on push to main)."; else echo "NOT READY: fix the FAIL lines above."; fi
exit "$fail"

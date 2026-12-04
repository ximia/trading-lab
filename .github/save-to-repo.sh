#!/usr/bin/env bash
# Commit what a script changed and push it to main (retries if another commit landed first).
# Usage: .github/save-to-repo.sh "commit message" path [path ...]
set -uo pipefail
msg="$1"; shift
git config user.name "lab-bot"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for p in "$@"; do [ -e "$p" ] && git add -A -- "$p"; done
if git diff --cached --quiet; then echo "Nothing to save."; exit 0; fi
git commit -q -m "$msg"
for i in 1 2 3 4; do
  if git pull -q --rebase origin main && git push -q origin HEAD:main; then echo "Saved to main."; exit 0; fi
  sleep $((i * 5))
done
echo "Could not push after 4 tries."; exit 1

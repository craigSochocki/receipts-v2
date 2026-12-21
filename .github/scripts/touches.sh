#!/usr/bin/env bash
# Prints "true" when the push or PR changes files that the named check covers, else "false".
# Usage: touches.sh python|site BASE HEAD. An unknown base (a new branch) counts as a change.
set -euo pipefail
check=$1 base=$2 head=$3

if [[ -z "$base" || "$base" =~ ^0+$ ]] || ! git cat-file -e "$base^{commit}" 2>/dev/null; then
  echo true
  exit 0
fi

covers() {
  case "$check:$1" in
    python:data/*SOURCE.md | python:data/results/*match-report.md | python:site/src/lib/screens.generated.ts) return 0 ;;
    python:site/public/zip-districts/*) return 0 ;;
    python:site/* | python:*.md) return 1 ;;
    python:*) return 0 ;;
    site:pipeline/tests/fixtures/shard_keys.json | site:pipeline/tests/fixtures/review_decision.json) return 0 ;;
    site:site/* | site:docs/* | site:.github/workflows/site.yml | site:.github/scripts/*) return 0 ;;
    *) return 1 ;;
  esac
}

while read -r file; do
  if covers "$file"; then
    echo true
    exit 0
  fi
done < <(git diff --name-only "$base...$head")
echo false

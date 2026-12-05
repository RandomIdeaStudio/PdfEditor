#!/usr/bin/env bash
# studio rule A8: CLAUDE.md is loaded into every session, so it should stay small.
# The budget is a recommendation: this check only warns and never fails the suite.
set -euo pipefail
MAX_LINES="${1:-200}"
MAX_BYTES="${2:-16384}"
FILE="$(cd "$(dirname "$0")/.." && pwd)/CLAUDE.md"
if [ ! -f "$FILE" ]; then echo "check-claude-md: no CLAUDE.md, skipped"; exit 0; fi
BYTES=$(wc -c < "$FILE" | tr -d ' ')
LINES=$(wc -l < "$FILE" | tr -d ' ')
if [ "$BYTES" -gt "$MAX_BYTES" ] || [ "$LINES" -gt "$MAX_LINES" ]; then
  echo "check-claude-md: WARNING - CLAUDE.md has $LINES lines and $BYTES bytes (recommended at most $MAX_LINES lines, $MAX_BYTES bytes). Consider moving details to docs/ with a one-line pointer (studio rule A8)."
else
  echo "check-claude-md: OK ($LINES lines, $BYTES bytes)"
fi
exit 0

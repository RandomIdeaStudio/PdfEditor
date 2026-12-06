#!/usr/bin/env bash
# Fix formatting and safe lint findings with ruff 0.17.6 (check with scripts/check-style.sh).
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"
"$PY" -m ruff format .
"$PY" -m ruff check --fix .

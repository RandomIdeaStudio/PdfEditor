#!/usr/bin/env bash
# Code style check (studio rule A12): ruff 0.17.6 format check + lint. Fails on any finding.
# Fix formatting with scripts/format.sh. Install: python3 -m pip install --user ruff==0.17.6
set -uo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"
failed=()

echo "check-style: ruff format --check"
"$PY" -m ruff format --check . || failed+=("ruff format (run scripts/format.sh)")

echo "check-style: ruff check"
"$PY" -m ruff check . || failed+=("ruff check (lint)")

if [ "${#failed[@]}" -gt 0 ]; then
  echo "check-style: FAILED - ${failed[*]}"
  exit 1
fi
echo "check-style: OK"

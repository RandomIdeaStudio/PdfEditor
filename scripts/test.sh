#!/usr/bin/env bash
# Whole test suite for Linux / cloud sessions (Windows: scripts/test.ps1).
# PDF Editor is a Windows app: on Linux, pywin32 (Office COM conversion) and winreg (context menu)
# are not available and the PySide6 GUI is not started. The tests only cover the pure core logic
# (core/, CLI entry point), which imports those Windows modules lazily, so they run here too.
# Setup: python3 -m pip install --user ruff==0.17.6 pytest pypdfium2 pypdf pillow PySide6
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PY="${PYTHON:-python3}"

# CLAUDE.md size budget (warning only, never fails).
bash scripts/check-claude-md.sh

# Code style (fails the suite).
bash scripts/check-style.sh

PYTHONPATH="$ROOT/src" "$PY" -m pytest -v

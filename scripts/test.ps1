$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

# CLAUDE.md size budget (warning only, never fails).
& "$Root\scripts\check-claude-md.ps1"

# Code style (fails the suite).
& "$Root\scripts\check-style.ps1"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$env:PYTHONPATH = "$Root\src"
python -m pytest -v
exit $LASTEXITCODE

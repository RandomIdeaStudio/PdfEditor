# Code style check (studio rule A12): ruff 0.17.6 format check + lint. Fails on any finding.
# Fix formatting with .\scripts\format.ps1. Install: python -m pip install --user ruff==0.17.6
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$failed = @()

Write-Host "check-style: ruff format --check"
python -m ruff format --check .
if ($LASTEXITCODE -ne 0) { $failed += "ruff format (run .\scripts\format.ps1)" }

Write-Host "check-style: ruff check"
python -m ruff check .
if ($LASTEXITCODE -ne 0) { $failed += "ruff check (lint)" }

if ($failed.Count -gt 0) {
    Write-Host "check-style: FAILED - $($failed -join '; ')"
    exit 1
}
Write-Host "check-style: OK"
exit 0

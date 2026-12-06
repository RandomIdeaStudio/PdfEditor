# studio rule A8: CLAUDE.md is loaded into every session, so it should stay small.
# The budget is a recommendation: this check only warns and never fails the suite.
param(
    [int]$MaxLines = 200,
    [int]$MaxBytes = 16384
)
$ErrorActionPreference = 'Stop'
$path = Join-Path (Split-Path -Parent $PSScriptRoot) 'CLAUDE.md'
if (-not (Test-Path $path)) { Write-Host "check-claude-md: no CLAUDE.md, skipped"; exit 0 }
$bytes = (Get-Item $path).Length
$lines = (Get-Content -Path $path -Encoding UTF8 | Measure-Object -Line).Lines
if ($bytes -gt $MaxBytes -or $lines -gt $MaxLines) {
    Write-Host "check-claude-md: WARNING - CLAUDE.md has $lines lines and $bytes bytes (recommended at most $MaxLines lines, $MaxBytes bytes). Consider moving details to docs/ with a one-line pointer (studio rule A8)."
} else {
    Write-Host "check-claude-md: OK ($lines lines, $bytes bytes)"
}
exit 0

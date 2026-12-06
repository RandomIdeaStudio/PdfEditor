# Fix formatting and safe lint findings with ruff 0.17.6 (check with .\scripts\check-style.ps1).
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

python -m ruff format .
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python -m ruff check --fix .
exit $LASTEXITCODE

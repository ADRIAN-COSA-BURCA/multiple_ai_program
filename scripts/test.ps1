# Run lint + tests inside the api container (no Python needed on Windows).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

docker compose exec -T api ruff check .
if ($LASTEXITCODE -ne 0) { throw "ruff check failed" }

docker compose exec -T api pytest -v
if ($LASTEXITCODE -ne 0) { throw "pytest failed" }

Write-Host "All checks passed." -ForegroundColor Green

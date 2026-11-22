# Start the stack, apply migrations, and check /health.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example"
}

docker compose up -d --build
if ($LASTEXITCODE -ne 0) { throw "docker compose up failed" }

Write-Host "Waiting for the api container to accept connections..."
$deadline = (Get-Date).AddMinutes(3)
do {
    Start-Sleep -Seconds 3
    try { $ok = (Invoke-WebRequest "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 }
    catch { $ok = $false }
} until ($ok -or (Get-Date) -gt $deadline)

docker compose exec -T api alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw "alembic upgrade failed" }

docker compose ps
Invoke-RestMethod "http://localhost:8000/health" | ConvertTo-Json

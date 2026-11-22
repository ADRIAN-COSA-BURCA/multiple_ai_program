# Stop the stack. Use -Volumes to also delete the MySQL data volume.
param([switch]$Volumes)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if ($Volumes) { docker compose down -v } else { docker compose down }

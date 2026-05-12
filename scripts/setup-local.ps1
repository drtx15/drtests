param(
    [switch]$SkipDocker,
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example"
}

if (-not (Test-Path ".venv")) {
    py -3 -m venv .venv
    Write-Host "Created .venv"
}

if (-not $SkipInstall) {
    .\.venv\Scripts\python.exe -m pip install --upgrade pip
    .\.venv\Scripts\python.exe -m pip install -r platform_requirements.txt
}

if (-not $SkipDocker) {
    docker compose up -d postgres adminer minio
    Write-Host "PostgreSQL: localhost:5432"
    Write-Host "Adminer:    http://127.0.0.1:8081"
    Write-Host "MinIO:      http://127.0.0.1:9001"
}

Write-Host ""
Write-Host "Next:"
Write-Host "  .\scripts\run-api.ps1"
Write-Host "  .\scripts\run-web.ps1"

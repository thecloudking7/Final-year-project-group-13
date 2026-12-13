# One-command Windows launcher for FinSight AI (Docker Compose or local dev)
param(
    [switch]$Local
)

if (-not $Local -and (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "Starting FinSight AI stack via Docker Compose..." -ForegroundColor Green
    if (-not (Test-Path ".env") -and (Test-Path ".env.example")) {
        Copy-Item ".env.example" ".env"
    }
    docker compose up --build
    exit $LASTEXITCODE
}

Write-Host "Starting FinSight AI locally (FastAPI :8000 + Vite :5173)..." -ForegroundColor Cyan
$py = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
Start-Process -NoNewWindow $py -ArgumentList "-m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000"
Set-Location frontend
npm run dev -- --host 127.0.0.1 --port 5173

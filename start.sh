#!/usr/bin/env bash
set -euo pipefail

if [ "${1:-}" != "--local" ] && command -v docker >/dev/null 2>&1; then
  echo "Starting FinSight AI stack via Docker Compose..."
  [ ! -f .env ] && [ -f .env.example ] && cp .env.example .env
  docker compose up --build
  exit 0
fi

echo "Starting FinSight AI locally (FastAPI :8000 + Vite :5173)..."
PY=".venv/bin/python"
[ ! -x "$PY" ] && PY="python3"

"$PY" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!
trap 'kill $BACKEND_PID 2>/dev/null || true' EXIT

cd frontend
npm run dev -- --host 127.0.0.1 --port 5173

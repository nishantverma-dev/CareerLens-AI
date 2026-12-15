#!/usr/bin/env bash
# One-command local start for macOS/Linux: sets up both apps on first run, then starts them.
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "==> Backend setup"
cd "$ROOT/backend"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env

echo "==> Frontend setup"
cd "$ROOT/frontend"
[ -d node_modules ] || npm install --no-audit --no-fund

echo "==> Starting API on http://127.0.0.1:8000 and app on http://localhost:5173 (Ctrl+C stops both)"
cd "$ROOT/backend"
uvicorn app.main:app --port 8000 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null' EXIT INT TERM
cd "$ROOT/frontend"
npm run dev

#!/usr/bin/env bash
# Run the FastAPI backend on the Replit-provided $PORT, serving both
# the API and the prebuilt Next.js static export on the same origin.
#
# Replit sets $PORT (e.g. 8080) automatically. The backend binds to
# 0.0.0.0:$PORT so the Replit reverse proxy can reach it.
set -euo pipefail

cd "$(dirname "$0")/.."

# Pick the backend port. Replit sets PORT; fall back to 8000 for safety.
export PORT="${PORT:-8000}"
export HOST="${HOST:-0.0.0.0}"

echo "==> Starting AI Interview Copilot on http://$HOST:$PORT"

cd backend
exec python -m uvicorn app.main:app --host "$HOST" --port "$PORT" --log-level "${LOG_LEVEL:-info}"
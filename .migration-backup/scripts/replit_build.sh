#!/usr/bin/env bash
# Build the frontend static export for production on Replit.
#
# - Runs `npm install` if node_modules is missing.
# - Sets NEXT_PUBLIC_API_BASE_URL to "" so the frontend uses a *relative*
#   URL for the backend (the FastAPI process serves both on the same
#   origin in this single-Repl topology). Empty string makes the
#   browser-side fetch resolve relative to the current origin, which
#   means the deployed app "just works" at the Repl's public URL
#   without anyone having to set a secret.
# - Produces frontend/out/, which the FastAPI process will mount.
set -euo pipefail

cd "$(dirname "$0")/../frontend"

if [ ! -d node_modules ]; then
  echo "==> Installing frontend dependencies"
  npm install --no-audit --no-fund
fi

echo "==> Building Next.js static export"
# Use empty string so the browser uses a relative URL — same-origin
# requests go through Replit's reverse proxy to the FastAPI process.
NEXT_PUBLIC_API_BASE_URL="" npm run build

echo "==> Build complete: frontend/out/"
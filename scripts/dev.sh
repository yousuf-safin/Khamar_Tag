#!/usr/bin/env bash
# Run the API and the web app side by side. Ctrl-C stops both.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API="$ROOT/apps/api"

if [ ! -x "$API/.venv/bin/uvicorn" ]; then
  echo "No venv yet. Run: make install" >&2
  exit 1
fi

cleanup() { kill 0 2>/dev/null || true; }
trap cleanup EXIT INT TERM

(cd "$API" && .venv/bin/uvicorn app.main:app --reload --port 8000) &
(cd "$ROOT" && pnpm --filter @khamar/web dev) &

echo ""
echo "  api  http://localhost:8000/health   docs http://localhost:8000/docs"
echo "  web  http://localhost:3000"
echo ""
wait

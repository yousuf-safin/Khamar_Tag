#!/usr/bin/env bash
# Regenerate apps/web/src/types/api.ts from the live OpenAPI schema.
# The API must be running (make dev-api) before this works.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCHEMA_URL="${SCHEMA_URL:-http://localhost:8000/openapi.json}"
OUT="$ROOT/apps/web/src/types/api.ts"

if ! curl -fsS "$SCHEMA_URL" -o /dev/null; then
  echo "Cannot reach $SCHEMA_URL — start the API first (make dev-api)." >&2
  exit 1
fi

cd "$ROOT"
pnpm --filter @khamar/web exec openapi-typescript "$SCHEMA_URL" -o "$OUT"
echo "wrote apps/web/src/types/api.ts"

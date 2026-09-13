#!/usr/bin/env bash
# Load the six demo animals from the prototype into the database.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/apps/api"

if [ ! -x .venv/bin/python ]; then
  echo "No venv yet. Run: make install" >&2
  exit 1
fi

.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed

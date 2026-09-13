#!/usr/bin/env bash
# Block until postgres answers, so `make dev` never races the database.
set -euo pipefail

for i in $(seq 1 40); do
  if docker exec khamar-postgres pg_isready -U khamar -d khamar_tag >/dev/null 2>&1; then
    echo "postgres ready"
    exit 0
  fi
  sleep 1
done

echo "postgres did not come up in 40s" >&2
exit 1

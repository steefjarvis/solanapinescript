#!/usr/bin/env bash
# Run the FastAPI dev server with hot reload.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT/apps/api"

if [[ -f "$REPO_ROOT/.env" ]]; then
  set -a; source "$REPO_ROOT/.env"; set +a
fi

exec uv run uvicorn src.main:app --host 0.0.0.0 --port "${API_PORT:-8000}" --reload

#!/usr/bin/env bash
# Convenience wrapper around the Python backfill CLI.
# Examples:
#   ./scripts/backfill.sh --all
#   ./scripts/backfill.sh --timeframe 1h --years 2
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT/apps/api"

if [[ -f "$REPO_ROOT/.env" ]]; then
  set -a; source "$REPO_ROOT/.env"; set +a
fi

exec uv run python -m scripts.backfill_candles "$@"

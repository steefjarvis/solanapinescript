#!/usr/bin/env bash
# Local native setup for macOS (no Docker).
# Installs Postgres 16 + TimescaleDB + pgvector + Redis via Homebrew,
# creates the jarvis database and role, and installs the API + Web dependencies.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

BLUE='\033[0;34m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

step() { echo -e "${BLUE}==>${NC} $1"; }
ok()   { echo -e "${GREEN}✓${NC} $1"; }
warn() { echo -e "${YELLOW}!${NC} $1"; }
fail() { echo -e "${RED}✗${NC} $1" >&2; exit 1; }

if [[ "$(uname)" != "Darwin" ]]; then
  fail "This script targets macOS. For Linux, install the same stack via your package manager."
fi

command -v brew >/dev/null || fail "Homebrew is required. See https://brew.sh"

# ---------- Load env ----------
if [[ ! -f .env ]]; then
  step "Creating .env from .env.example"
  cp .env.example .env
fi
set -a; source .env; set +a

PG_USER="${POSTGRES_USER:-jarvis}"
PG_PASS="${POSTGRES_PASSWORD:-jarvis_dev_change_me}"
PG_DB="${POSTGRES_DB:-jarvis}"
PG_HOST="${POSTGRES_HOST:-localhost}"
PG_PORT="${POSTGRES_PORT:-5432}"

# ---------- Brew packages ----------
# Phase 0 uses plain Postgres 16. TimescaleDB and pgvector are deferred to Phase 2 —
# they're a source-compile pain on modern macOS (Sequoia build failures are a known issue)
# and we don't need them for candle ingestion and the dashboard.
step "Installing Postgres 16 and Redis (if missing)"

install_if_missing() {
  local pkg="$1"
  if brew list --formula "$pkg" >/dev/null 2>&1; then
    ok "$pkg already installed"
  else
    brew install "$pkg"
  fi
}

install_if_missing postgresql@16
install_if_missing redis

# Make sure postgresql@16 is on PATH.
PG_PREFIX="$(brew --prefix postgresql@16)"
export PATH="$PG_PREFIX/bin:$PATH"

# ---------- Start services ----------
step "Starting Postgres and Redis via brew services"
brew services restart postgresql@16 >/dev/null
brew services start redis >/dev/null || brew services restart redis >/dev/null

# Wait for Postgres to accept connections.
for i in {1..30}; do
  if pg_isready -h "$PG_HOST" -p "$PG_PORT" >/dev/null 2>&1; then
    ok "Postgres ready"
    break
  fi
  sleep 1
  [[ $i -eq 30 ]] && fail "Postgres did not become ready in 30s"
done

# ---------- Create role + database ----------
step "Ensuring role '$PG_USER' and database '$PG_DB' exist"

role_exists=$(psql -h "$PG_HOST" -p "$PG_PORT" -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='$PG_USER'" || true)
if [[ "$role_exists" != "1" ]]; then
  psql -h "$PG_HOST" -p "$PG_PORT" -d postgres -c "CREATE ROLE $PG_USER LOGIN PASSWORD '$PG_PASS' CREATEDB;" >/dev/null
  ok "Created role $PG_USER"
else
  ok "Role $PG_USER exists"
fi

db_exists=$(psql -h "$PG_HOST" -p "$PG_PORT" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$PG_DB'" || true)
if [[ "$db_exists" != "1" ]]; then
  psql -h "$PG_HOST" -p "$PG_PORT" -d postgres -c "CREATE DATABASE $PG_DB OWNER $PG_USER;" >/dev/null
  ok "Created database $PG_DB"
else
  ok "Database $PG_DB exists"
fi

step "Enabling pg_trgm in $PG_DB"
psql -h "$PG_HOST" -p "$PG_PORT" -d "$PG_DB" -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;" >/dev/null
ok "Extension enabled"

# ---------- API deps (uv) ----------
step "Setting up Python API (apps/api) via uv"
if ! command -v uv >/dev/null; then
  warn "uv not found — installing via Homebrew"
  brew install uv
fi
(
  cd apps/api
  uv venv --python 3.12
  uv pip install -e ".[dev,ml]"
)
ok "API deps installed (apps/api/.venv)"

# ---------- Run Alembic migrations ----------
step "Running Alembic migrations"
(
  cd apps/api
  PGPASSWORD="$PG_PASS" uv run alembic upgrade head
)
ok "Migrations applied"

# ---------- Web deps (pnpm) ----------
step "Setting up Next.js web (apps/web) via pnpm"
if ! command -v pnpm >/dev/null; then
  warn "pnpm not found — installing via Homebrew"
  brew install pnpm
fi
pnpm install
ok "Web deps installed"

echo
ok "Setup complete."
echo
echo "Next steps:"
echo "  1. Backfill SOL candles:"
echo "       ./scripts/backfill.sh --all"
echo "  2. In one terminal, start the API:"
echo "       ./scripts/dev-api.sh"
echo "  3. In another terminal, start the web:"
echo "       ./scripts/dev-web.sh"
echo "  4. Open http://localhost:3000"

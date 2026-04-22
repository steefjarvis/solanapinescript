# JARVIS — SOL Perp Trading Assistant

Personal trading assistant for SOLUSDT perpetual futures on Binance, combining a **strategy lab**, a **Pine Script generator** for TradingView backtests, and an **execution bridge** (TradingView webhooks → Binance Futures API) with AI-assisted analysis (Claude) and strict risk controls.

> **Scope V1**: SOL-only, intraday (15m–4h), local dev first, testnet → paper → real progressive rollout. See [plan](../.claude/plans/1-scalping-ou-intraday-snazzy-thompson.md).

## Monorepo layout

```
apps/
  web/           Next.js 15 + TypeScript + Tailwind + shadcn/ui dashboard
  api/           Python 3.12 + FastAPI backend (ingestion, strategies, AI, execution)
packages/
  shared/        Shared TypeScript types + JSON schemas
infra/
  docker-compose.yml   Postgres+TimescaleDB, Redis, API, Web
scripts/         Ad-hoc scripts (backfill, seeds)
```

## Prerequisites (macOS, native — no Docker)

- [Homebrew](https://brew.sh) — used to install Postgres 16 and Redis
- Node.js 20+ and `pnpm` (auto-installed by setup script if missing)
- Python 3.12+ and [uv](https://docs.astral.sh/uv/) (auto-installed by setup script if missing)
- Anthropic API key for Phase 1+ ([console.anthropic.com](https://console.anthropic.com))
- Binance **Testnet** API keys for Phase 4

> **Phase 0 scope**: plain Postgres is enough for candle storage at the scale we work with. TimescaleDB (for hypertable partitioning) and pgvector (for news embeddings) are added in Phase 2 when they're actually needed, via a Phase 2 migration and an update to the setup script.

## First boot

```bash
# One-time setup: installs Postgres+TimescaleDB+pgvector+Redis, creates the db,
# runs migrations, installs API + Web deps.
./scripts/local-setup.sh

# Fetch ~2 years of SOLUSDT perp candles (takes ~2-5 min).
./scripts/backfill.sh --all

# In one terminal:
./scripts/dev-api.sh         # FastAPI on http://localhost:8000  (docs at /docs)

# In another terminal:
./scripts/dev-web.sh         # Next.js on http://localhost:3000
```

Live candle updates kick in automatically (APScheduler cron jobs in the API process).

## Phase 0 verification

1. `./scripts/local-setup.sh` completes without errors.
2. `curl localhost:8000/health` returns `{"status":"ok"}`.
3. `curl localhost:8000/health/db` returns `{"status":"ok","db":"reachable"}`.
4. After the backfill, `curl 'localhost:8000/api/candles?timeframe=1h&limit=5'` returns the 5 most recent 1h candles.
5. Dashboard at `localhost:3000` shows the SOLUSDT candle chart with the last close price.
6. `psql -U jarvis -d jarvis -c "SELECT count(*) FROM candles WHERE timeframe='1h';"` returns >17,000 rows (≈2 years).

## Manual equivalents

If you prefer to run things yourself instead of via `local-setup.sh`:

```bash
# Install stack
brew install postgresql@16 redis uv pnpm

brew services start postgresql@16
brew services start redis

# Create role + DB + pg_trgm
createuser -s jarvis                              # or CREATE ROLE jarvis LOGIN PASSWORD '...' CREATEDB;
createdb -O jarvis jarvis
psql -d jarvis -c "CREATE EXTENSION pg_trgm;"

# API
cd apps/api && uv venv --python 3.12 && uv pip install -e ".[dev,ml]"
uv run alembic upgrade head

# Web
cd ../.. && pnpm install
```

## Environment variables

See `.env.example` for the full list. Notable ones:

- `ANTHROPIC_API_KEY` — required for Phase 1+
- `BINANCE_API_KEY` / `BINANCE_API_SECRET` — required for Phase 4 (live execution)
- `BINANCE_TESTNET` — `true` during Phase 4 ramp-up
- `EXECUTION_MODE` — `testnet` | `paper` | `real`

## Risk disclaimer

This is a personal trading tool. Automated trading can lose money. The app enforces several hard limits (daily loss cap, consecutive loss pause, kill switch) but no system is foolproof. Start on **testnet**, validate on **paper**, then go real with small caps. See `trading_preferences.md` in memory for codified risk rules.

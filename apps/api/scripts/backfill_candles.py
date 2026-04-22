"""Backfill SOLUSDT perp OHLCV candles into TimescaleDB.

Usage (from apps/api):

    python -m scripts.backfill_candles --timeframe 1h --years 2
    python -m scripts.backfill_candles --timeframe 15m --years 1
    python -m scripts.backfill_candles --all

`--all` runs 1m (60d) + 5m (180d) + 15m (1y) + 1h (2y) + 4h (3y) + 1d (5y), which balances
granularity needs against history depth that's actually available for SOL.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta, timezone

from loguru import logger

from src.db.session import SessionLocal
from src.ingestion.binance import TIMEFRAMES, backfill
from src.logging import configure_logging

DEFAULT_DEPTHS: dict[str, int] = {
    "1m": 60,
    "5m": 180,
    "15m": 365,
    "1h": 365 * 2,
    "4h": 365 * 3,
    "1d": 365 * 5,
}


async def _run(timeframe: str, days: int) -> None:
    start = datetime.now(timezone.utc) - timedelta(days=days)
    async with SessionLocal() as session:
        total = await backfill(session, timeframe=timeframe, start=start)
        logger.success("Backfill {} done: {} rows ({} days)", timeframe, total, days)


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeframe", choices=list(TIMEFRAMES))
    parser.add_argument("--years", type=float, help="Override depth in years.")
    parser.add_argument("--all", action="store_true", help="Backfill all timeframes with sensible depths.")
    args = parser.parse_args()

    if args.all:
        for tf, days in DEFAULT_DEPTHS.items():
            asyncio.run(_run(tf, days))
        return

    if not args.timeframe:
        parser.error("--timeframe is required unless --all is passed")

    days = int((args.years or 2) * 365) if args.years else DEFAULT_DEPTHS[args.timeframe]
    asyncio.run(_run(args.timeframe, days))


if __name__ == "__main__":
    main()

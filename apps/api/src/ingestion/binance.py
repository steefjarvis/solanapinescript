from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import ccxt.async_support as ccxt_async
from loguru import logger
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import retry, stop_after_attempt, wait_exponential

from ..db.models import Candle

DEFAULT_SYMBOL = "SOL/USDT:USDT"  # ccxt unified for Binance USD-M perp
DEFAULT_DB_SYMBOL = "SOLUSDT"
TIMEFRAMES: tuple[str, ...] = ("1m", "5m", "15m", "1h", "4h", "1d")

_TF_MS: dict[str, int] = {
    "1m": 60_000,
    "5m": 5 * 60_000,
    "15m": 15 * 60_000,
    "1h": 60 * 60_000,
    "4h": 4 * 60 * 60_000,
    "1d": 24 * 60 * 60_000,
}


@dataclass(slots=True)
class CandleRow:
    symbol: str
    timeframe: str
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


def make_client() -> ccxt_async.binanceusdm:
    client = ccxt_async.binanceusdm({
        "enableRateLimit": True,
        "options": {"defaultType": "future"},
    })
    return client


@retry(wait=wait_exponential(multiplier=1, min=1, max=30), stop=stop_after_attempt(5))
async def fetch_ohlcv_page(
    client: ccxt_async.binanceusdm,
    symbol: str,
    timeframe: str,
    since_ms: int,
    limit: int = 1000,
) -> list[list[float]]:
    return await client.fetch_ohlcv(symbol, timeframe=timeframe, since=since_ms, limit=limit)


async def upsert_candles(session: AsyncSession, rows: list[CandleRow]) -> int:
    if not rows:
        return 0
    stmt = insert(Candle).values([
        {
            "symbol": r.symbol,
            "timeframe": r.timeframe,
            "open_time": r.open_time,
            "open": r.open,
            "high": r.high,
            "low": r.low,
            "close": r.close,
            "volume": r.volume,
        }
        for r in rows
    ])
    stmt = stmt.on_conflict_do_update(
        index_elements=["symbol", "timeframe", "open_time"],
        set_={
            "open": stmt.excluded.open,
            "high": stmt.excluded.high,
            "low": stmt.excluded.low,
            "close": stmt.excluded.close,
            "volume": stmt.excluded.volume,
        },
    )
    result = await session.execute(stmt)
    await session.commit()
    return result.rowcount or 0


async def backfill(
    session: AsyncSession,
    timeframe: str,
    start: datetime,
    end: datetime | None = None,
    symbol: str = DEFAULT_SYMBOL,
    db_symbol: str = DEFAULT_DB_SYMBOL,
) -> int:
    end = end or datetime.now(timezone.utc)
    since_ms = int(start.timestamp() * 1000)
    end_ms = int(end.timestamp() * 1000)
    tf_ms = _TF_MS[timeframe]

    client = make_client()
    total = 0
    try:
        while since_ms < end_ms:
            raw = await fetch_ohlcv_page(client, symbol, timeframe, since_ms, limit=1000)
            if not raw:
                break

            rows = [
                CandleRow(
                    symbol=db_symbol,
                    timeframe=timeframe,
                    open_time=datetime.fromtimestamp(c[0] / 1000, tz=timezone.utc),
                    open=c[1],
                    high=c[2],
                    low=c[3],
                    close=c[4],
                    volume=c[5],
                )
                for c in raw
                if c[0] < end_ms
            ]
            inserted = await upsert_candles(session, rows)
            total += inserted

            last_open = raw[-1][0]
            next_since = last_open + tf_ms
            if next_since <= since_ms:
                break
            since_ms = next_since
            logger.info(
                "backfill {} {}: {} rows, cursor={}",
                db_symbol,
                timeframe,
                total,
                datetime.fromtimestamp(since_ms / 1000, tz=timezone.utc).isoformat(),
            )
    finally:
        await client.close()

    return total


async def fetch_recent(
    session: AsyncSession,
    timeframe: str,
    bars: int = 3,
    symbol: str = DEFAULT_SYMBOL,
    db_symbol: str = DEFAULT_DB_SYMBOL,
) -> int:
    """Fetch the last `bars` candles for live updates. Safe to run every minute."""
    tf_ms = _TF_MS[timeframe]
    since_ms = int((datetime.now(timezone.utc) - timedelta(milliseconds=tf_ms * bars)).timestamp() * 1000)

    client = make_client()
    try:
        raw = await fetch_ohlcv_page(client, symbol, timeframe, since_ms, limit=bars + 2)
    finally:
        await client.close()

    if not raw:
        return 0

    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    rows = [
        CandleRow(
            symbol=db_symbol,
            timeframe=timeframe,
            open_time=datetime.fromtimestamp(c[0] / 1000, tz=timezone.utc),
            open=c[1],
            high=c[2],
            low=c[3],
            close=c[4],
            volume=c[5],
        )
        for c in raw
        if c[0] + tf_ms <= now_ms  # skip the currently-forming (unclosed) candle
    ]
    return await upsert_candles(session, rows)

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Candle
from ..db.session import get_session

router = APIRouter()

Timeframe = Literal["1m", "5m", "15m", "1h", "4h", "1d"]


class CandleOut(BaseModel):
    time: int  # Unix seconds — expected format for TradingView Lightweight Charts
    open: float
    high: float
    low: float
    close: float
    volume: float


@router.get("", response_model=list[CandleOut])
async def list_candles(
    symbol: str = Query("SOLUSDT", description="Binance symbol (e.g. SOLUSDT)"),
    timeframe: Timeframe = Query("1h"),
    limit: int = Query(500, ge=1, le=5000),
    since: datetime | None = Query(None),
    session: AsyncSession = Depends(get_session),
) -> list[CandleOut]:
    stmt = (
        select(Candle)
        .where(Candle.symbol == symbol, Candle.timeframe == timeframe)
        .order_by(Candle.open_time.desc())
        .limit(limit)
    )
    if since is not None:
        stmt = stmt.where(Candle.open_time >= since)

    result = await session.execute(stmt)
    rows = list(result.scalars().all())
    if not rows:
        raise HTTPException(status_code=404, detail="No candles for symbol/timeframe")

    rows.reverse()
    return [
        CandleOut(
            time=int(c.open_time.timestamp()),
            open=float(c.open),
            high=float(c.high),
            low=float(c.low),
            close=float(c.close),
            volume=float(c.volume),
        )
        for c in rows
    ]

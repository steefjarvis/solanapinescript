from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger

from ..db.session import SessionLocal
from .binance import fetch_recent


class IngestionScheduler:
    """Periodic job runner for data ingestion. Starts with candle live updates; other
    ingestion jobs (funding, OI, news, macro) get plugged in here in Phase 2."""

    def __init__(self) -> None:
        self._scheduler = AsyncIOScheduler(timezone="UTC")

    async def start(self) -> None:
        self._scheduler.add_job(
            self._tick_candles,
            "cron",
            minute="*",
            id="candles_1m",
            kwargs={"timeframes": ("1m", "5m", "15m")},
            max_instances=1,
            coalesce=True,
        )
        self._scheduler.add_job(
            self._tick_candles,
            "cron",
            minute="1,16,31,46",
            id="candles_htf",
            kwargs={"timeframes": ("1h", "4h", "1d")},
            max_instances=1,
            coalesce=True,
        )
        self._scheduler.start()
        logger.info("IngestionScheduler started")

    async def stop(self) -> None:
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)
            logger.info("IngestionScheduler stopped")

    @staticmethod
    async def _tick_candles(timeframes: tuple[str, ...]) -> None:
        async with SessionLocal() as session:
            for tf in timeframes:
                try:
                    n = await fetch_recent(session, timeframe=tf, bars=3)
                    if n:
                        logger.debug("live candles updated: tf={} rows={}", tf, n)
                except Exception as e:
                    logger.warning("live candle fetch failed tf={}: {}", tf, e)

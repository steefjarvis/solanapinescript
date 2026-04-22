from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from .api import candles, health
from .config import get_settings
from .ingestion.scheduler import IngestionScheduler
from .logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings = get_settings()
    logger.info("Starting JARVIS API — execution_mode={}", settings.execution_mode)

    scheduler = IngestionScheduler()
    await scheduler.start()
    app.state.scheduler = scheduler

    try:
        yield
    finally:
        logger.info("Shutting down JARVIS API")
        await scheduler.stop()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="JARVIS API",
        version="0.1.0",
        description="Personal SOL perp trading assistant.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, tags=["health"])
    app.include_router(candles.router, prefix="/api/candles", tags=["candles"])

    return app


app = create_app()

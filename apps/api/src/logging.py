import sys

from loguru import logger

from .config import get_settings


def configure_logging() -> None:
    logger.remove()
    logger.add(
        sys.stdout,
        level=get_settings().api_log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        backtrace=True,
        diagnose=False,
    )

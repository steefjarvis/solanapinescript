"""Macro-series blocks (no source; series_id replaces it)."""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from .base import BaseBlock
from .technical import _StrictParams

# V1 macro series enum — extend as ingestion grows.
MacroSeriesId = Literal["DXY", "BTC_DOM", "SPX", "ETHBTC"]
MACRO_SERIES_IDS: tuple[str, ...] = ("DXY", "BTC_DOM", "SPX", "ETHBTC")


class MacroTrendParams(_StrictParams):
    series_id: MacroSeriesId
    direction: Literal["up", "down"]
    lookback_bars: int = Field(ge=2)


class MacroTrendBlock(BaseBlock):
    type: Literal["macro_trend"]
    params: MacroTrendParams

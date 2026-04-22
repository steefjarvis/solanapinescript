"""Context blocks: strategy-wide filters (regime, news)."""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from .base import BaseBlock
from .technical import _StrictParams

Regime = Literal[
    "trending_up", "trending_down", "range_lo_vol", "range_hi_vol", "vol_spike"
]
REGIMES: tuple[str, ...] = (
    "trending_up",
    "trending_down",
    "range_lo_vol",
    "range_hi_vol",
    "vol_spike",
)

ImpactLevel = Literal["low", "med", "high"]


class RegimeParams(_StrictParams):
    allowed: list[Regime] = Field(min_length=1)


class RegimeBlock(BaseBlock):
    type: Literal["regime"]
    params: RegimeParams


class NewsBlackoutParams(_StrictParams):
    minutes_before: int = Field(ge=0)
    minutes_after: int = Field(default=0, ge=0)
    impact_min: ImpactLevel


class NewsBlackoutBlock(BaseBlock):
    type: Literal["news_blackout"]
    params: NewsBlackoutParams

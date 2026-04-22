"""Block discriminated union keyed on `type`."""
from __future__ import annotations

from typing import Annotated, Union

from pydantic import Field

from .context import NewsBlackoutBlock, RegimeBlock
from .cross_asset import RelativeStrengthBlock
from .derivatives import FundingThresholdBlock
from .macro import MacroTrendBlock
from .technical import (
    BbWidthZscoreBlock,
    BreakoutBlock,
    EmaAlignmentBlock,
    RsiRangeBlock,
    VolumeSpikeBlock,
)

Block = Annotated[
    Union[
        EmaAlignmentBlock,
        RsiRangeBlock,
        BreakoutBlock,
        VolumeSpikeBlock,
        BbWidthZscoreBlock,
        RelativeStrengthBlock,
        FundingThresholdBlock,
        MacroTrendBlock,
        RegimeBlock,
        NewsBlackoutBlock,
    ],
    Field(discriminator="type"),
]

BLOCK_TYPES: tuple[str, ...] = (
    "ema_alignment",
    "rsi_range",
    "breakout",
    "volume_spike",
    "bb_width_zscore",
    "relative_strength",
    "funding_threshold",
    "macro_trend",
    "regime",
    "news_blackout",
)

__all__ = ["Block", "BLOCK_TYPES"]

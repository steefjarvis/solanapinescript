"""Single-asset technical blocks."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .base import BaseBlock


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EmaAlignmentParams(_StrictParams):
    fast: int = Field(ge=2)
    slow: int = Field(ge=3)
    direction: Literal["up", "down"]

    @model_validator(mode="after")
    def _fast_lt_slow(self):
        if self.fast >= self.slow:
            raise ValueError(f"fast ({self.fast}) must be < slow ({self.slow})")
        return self


class EmaAlignmentBlock(BaseBlock):
    type: Literal["ema_alignment"]
    params: EmaAlignmentParams


class RsiRangeParams(_StrictParams):
    period: int = Field(default=14, ge=2)
    min: float = Field(ge=0, le=100)
    max: float = Field(ge=0, le=100)

    @model_validator(mode="after")
    def _min_lt_max(self):
        if self.min >= self.max:
            raise ValueError(f"min ({self.min}) must be < max ({self.max})")
        return self


class RsiRangeBlock(BaseBlock):
    type: Literal["rsi_range"]
    params: RsiRangeParams


class BreakoutParams(_StrictParams):
    lookback_bars: int = Field(ge=2)
    direction: Literal["up", "down"]


class BreakoutBlock(BaseBlock):
    type: Literal["breakout"]
    params: BreakoutParams


class VolumeSpikeParams(_StrictParams):
    period: int = Field(default=20, ge=2)
    factor: float = Field(gt=1.0)


class VolumeSpikeBlock(BaseBlock):
    type: Literal["volume_spike"]
    params: VolumeSpikeParams


class BbWidthZscoreParams(_StrictParams):
    period: int = Field(default=20, ge=5)
    zscore_lookback: int = Field(default=100, ge=20)
    lt: float | None = None
    gt: float | None = None

    @model_validator(mode="after")
    def _exactly_one_of_lt_gt(self):
        provided = sum(x is not None for x in (self.lt, self.gt))
        if provided != 1:
            raise ValueError("exactly one of lt/gt must be provided")
        return self


class BbWidthZscoreBlock(BaseBlock):
    type: Literal["bb_width_zscore"]
    params: BbWidthZscoreParams

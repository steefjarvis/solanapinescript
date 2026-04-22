"""Exit model: stop_loss (union), take_profit list, time_stop, break_even.

Subsequent tasks add TakeProfitLevel, TimeStop, BreakEven, and the top-level Exit.
"""
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field

from .common import Timeframe


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- stop_loss variants ---


class AtrStopParams(_Strict):
    period: int = Field(ge=2)
    mult: float = Field(gt=0)
    tf: Timeframe | None = None


class AtrStop(_Strict):
    type: Literal["atr"]
    params: AtrStopParams


class FixedPctStopParams(_Strict):
    value: float = Field(gt=0)


class FixedPctStop(_Strict):
    type: Literal["fixed_pct"]
    params: FixedPctStopParams


class SwingStopParams(_Strict):
    lookback_bars: int = Field(ge=2)
    tf: Timeframe | None = None


class SwingStop(_Strict):
    type: Literal["swing"]
    params: SwingStopParams


StopLoss = Annotated[
    Union[AtrStop, FixedPctStop, SwingStop],
    Field(discriminator="type"),
]

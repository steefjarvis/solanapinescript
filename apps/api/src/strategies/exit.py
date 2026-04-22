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


# --- take_profit ---


class TakeProfitLevel(_Strict):
    r_multiple: float = Field(gt=0)
    close_pct: float = Field(gt=0, le=100)
    trail: bool = False


# --- time_stop / break_even ---


class TimeStop(_Strict):
    bars: int = Field(ge=1)


class BreakEven(_Strict):
    after_r: float = Field(gt=0)


# --- full Exit ---


class Exit(_Strict):
    stop_loss: StopLoss
    take_profit: list[TakeProfitLevel] = Field(min_length=1)
    time_stop: TimeStop | None = None
    break_even: BreakEven | None = None

    @staticmethod
    def _check_take_profit(tps: list[TakeProfitLevel]) -> None:
        for i, tp in enumerate(tps[:-1]):
            if tp.trail:
                raise ValueError(
                    f"take_profit[{i}].trail=true is only allowed on the last level"
                )

        for i in range(1, len(tps)):
            if tps[i].r_multiple <= tps[i - 1].r_multiple:
                raise ValueError(
                    "take_profit r_multiple values must be strictly increasing "
                    f"(index {i}: {tps[i].r_multiple} <= {tps[i - 1].r_multiple})"
                )

        total = sum(tp.close_pct for tp in tps)
        last_trails = tps[-1].trail
        if total > 100:
            raise ValueError(
                f"take_profit close_pct sum must be <= 100 (got {total})"
            )
        if total < 100 and not last_trails:
            raise ValueError(
                "take_profit close_pct sum must equal 100, "
                "or the last level must have trail=true (got "
                f"{total} without trailing last level)"
            )

    def model_post_init(self, __context) -> None:  # type: ignore[override]
        self._check_take_profit(self.take_profit)

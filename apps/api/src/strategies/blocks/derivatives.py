"""Perp-derivatives blocks (funding, OI, etc.). V1: funding_threshold only."""
from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from .base import BaseBlock
from .technical import _StrictParams


class FundingThresholdParams(_StrictParams):
    gt: float | None = None
    lt: float | None = None
    consecutive: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def _exactly_one_of_gt_lt(self):
        provided = sum(x is not None for x in (self.gt, self.lt))
        if provided != 1:
            raise ValueError("exactly one of gt/lt must be provided")
        return self


class FundingThresholdBlock(BaseBlock):
    type: Literal["funding_threshold"]
    params: FundingThresholdParams

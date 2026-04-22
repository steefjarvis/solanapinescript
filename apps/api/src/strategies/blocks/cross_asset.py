"""Cross-asset blocks (RS-style comparisons)."""
from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from .base import BaseBlock, SymbolStr
from .technical import _StrictParams


class RelativeStrengthParams(_StrictParams):
    vs: SymbolStr
    lookback: int = Field(ge=2)
    min_ratio: float = Field(gt=0)


class RelativeStrengthBlock(BaseBlock):
    type: Literal["relative_strength"]
    params: RelativeStrengthParams

    @model_validator(mode="after")
    def _vs_not_equal_source(self):
        # Only check when source is explicit. If None, the strategy-level asset
        # is compared against params.vs by the runtime; the schema-level check
        # for defaulted sources happens in StrategyConfig.
        if self.source is not None and self.params.vs == self.source:
            raise ValueError(f"vs ({self.params.vs}) must differ from source")
        return self

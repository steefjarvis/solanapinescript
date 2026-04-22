"""Top-level StrategyConfig and nested Meta / Entry / Setup models.

Cross-cutting constraints applied here (not in individual block files):
- unique setup names within a strategy
- block `tf` >= strategy `timeframe`
- relative_strength `params.vs` != effective source (explicit or strategy asset)
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .blocks import Block
from .blocks.base import SymbolStr
from .blocks.cross_asset import RelativeStrengthBlock
from .common import Side, Timeframe, compare_timeframes
from .exit import Exit
from .sizing import Sizing

NonEmptyStr = Annotated[str, StringConstraints(min_length=1)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Meta(_Strict):
    name: NonEmptyStr
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    notes: str | None = None


class Setup(_Strict):
    name: NonEmptyStr
    side: Side
    all_of: list[Block] = Field(min_length=1)
    filters: list[Block] = Field(default_factory=list)


class Entry(_Strict):
    setups: list[Setup] = Field(min_length=1)


class StrategyConfig(_Strict):
    schema_version: Literal[1]
    meta: Meta
    asset: SymbolStr
    timeframe: Timeframe
    entry: Entry
    exit: Exit
    sizing: Sizing

    @model_validator(mode="after")
    def _unique_setup_names(self):
        names = [s.name for s in self.entry.setups]
        dupes = {n for n in names if names.count(n) > 1}
        if dupes:
            raise ValueError(f"Duplicate setup names: {sorted(dupes)}")
        return self

    @model_validator(mode="after")
    def _block_tf_not_below_strategy(self):
        for si, setup in enumerate(self.entry.setups):
            for loc in ("all_of", "filters"):
                for bi, block in enumerate(getattr(setup, loc)):
                    if block.tf is None:
                        continue
                    if compare_timeframes(block.tf, self.timeframe) < 0:
                        raise ValueError(
                            f"setups[{si}].{loc}[{bi}].tf ({block.tf}) must be >= "
                            f"strategy timeframe ({self.timeframe})"
                        )
        return self

    @model_validator(mode="after")
    def _relative_strength_vs_not_equal_effective_source(self):
        for si, setup in enumerate(self.entry.setups):
            for loc in ("all_of", "filters"):
                for bi, block in enumerate(getattr(setup, loc)):
                    if not isinstance(block, RelativeStrengthBlock):
                        continue
                    effective_source = block.source or self.asset
                    if block.params.vs == effective_source:
                        raise ValueError(
                            f"setups[{si}].{loc}[{bi}]: relative_strength.params.vs "
                            f"({block.params.vs}) must differ from effective source "
                            f"({effective_source})"
                        )
        return self

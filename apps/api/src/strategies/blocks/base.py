"""Common envelope for every block.

Subclasses set `type: Literal["..."]` and `params: <TypedParams>`.
`tf` and `source` are optional overrides; when None, the strategy-level
timeframe/asset are used at evaluation time.
"""
from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from ..common import Timeframe

SymbolStr = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9]+$")]


class BaseBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tf: Timeframe | None = None
    source: SymbolStr | None = None

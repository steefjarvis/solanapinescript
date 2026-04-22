"""Fixed-risk sizing model.

risk_amount = (risk_pct / 100) * equity
qty         = risk_amount / abs(entry - sl_price)
then capped by max_leverage and optional max_notional_pct_equity.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Sizing(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_pct: float = Field(ge=0.25, le=2.0, description="% of equity risked per trade")
    max_leverage: int = Field(ge=1, le=10, description="cap on effective leverage")
    max_notional_pct_equity: float | None = Field(
        default=None,
        gt=0,
        le=500,
        description="optional hard cap on position notional as % of equity",
    )

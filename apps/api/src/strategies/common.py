"""Shared primitives used across strategy schema modules.

Timeframes have a strict ordering: 1m < 5m < 15m < 1h < 4h < 1d.
Block timeframes must be >= the strategy's timeframe (enforced later in schema.py).

Symbols use the DB canonical form: uppercase A-Z0-9 only, no separators, no suffix.
The Pine generator layers on the BINANCE: prefix and .P suffix at emit time.
"""
from __future__ import annotations

import re
from typing import Literal

Timeframe = Literal["1m", "5m", "15m", "1h", "4h", "1d"]
Side = Literal["long", "short"]

TIMEFRAMES: tuple[Timeframe, ...] = ("1m", "5m", "15m", "1h", "4h", "1d")

_TIMEFRAME_RANK: dict[str, int] = {tf: i for i, tf in enumerate(TIMEFRAMES)}

_SYMBOL_RE = re.compile(r"^[A-Z0-9]+$")


def compare_timeframes(a: str, b: str) -> int:
    """Return negative / zero / positive if a < / == / > b. Raises on unknown input."""
    if a not in _TIMEFRAME_RANK:
        raise ValueError(f"unknown timeframe: {a!r}")
    if b not in _TIMEFRAME_RANK:
        raise ValueError(f"unknown timeframe: {b!r}")
    return _TIMEFRAME_RANK[a] - _TIMEFRAME_RANK[b]


def is_valid_symbol(s: str) -> bool:
    return bool(_SYMBOL_RE.match(s))

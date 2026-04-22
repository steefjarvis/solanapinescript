"""Test fixtures for strategy schema tests.

minimal_strategy() returns a dict of the smallest valid JARVIS strategy:
one long setup with one block, ATR stop, one TP at 2R full close, default sizing.
Tests mutate a copy to exercise specific error paths.
"""
from __future__ import annotations

import copy
from typing import Any

import pytest


def _minimal() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "meta": {"name": "test strategy"},
        "asset": "SOLUSDT",
        "timeframe": "1h",
        "entry": {
            "setups": [
                {
                    "name": "primary",
                    "side": "long",
                    "all_of": [
                        {
                            "type": "ema_alignment",
                            "params": {"fast": 21, "slow": 50, "direction": "up"},
                        }
                    ],
                    "filters": [],
                }
            ]
        },
        "exit": {
            "stop_loss": {"type": "atr", "params": {"period": 14, "mult": 1.5}},
            "take_profit": [{"r_multiple": 2.0, "close_pct": 100}],
        },
        "sizing": {"risk_pct": 1.0, "max_leverage": 5},
    }


@pytest.fixture
def minimal_strategy() -> dict[str, Any]:
    return _minimal()


@pytest.fixture
def strategy_factory():
    """Returns a callable that produces a fresh deep copy of the minimal strategy each call."""

    def _build(**overrides: Any) -> dict[str, Any]:
        base = copy.deepcopy(_minimal())
        base.update(overrides)
        return base

    return _build

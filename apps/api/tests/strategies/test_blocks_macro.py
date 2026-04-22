from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.strategies.blocks.macro import MACRO_SERIES_IDS, MacroTrendBlock


class TestMacroTrend:
    def test_happy_path(self):
        b = MacroTrendBlock.model_validate(
            {
                "type": "macro_trend",
                "tf": "1d",
                "params": {"series_id": "DXY", "direction": "down", "lookback_bars": 20},
            }
        )
        assert b.params.series_id == "DXY"
        assert b.params.direction == "down"

    def test_series_ids_locked_v1_set(self):
        assert set(MACRO_SERIES_IDS) == {"DXY", "BTC_DOM", "SPX", "ETHBTC"}

    def test_unknown_series_id(self):
        with pytest.raises(ValidationError):
            MacroTrendBlock.model_validate(
                {
                    "type": "macro_trend",
                    "params": {"series_id": "GOLD", "direction": "up", "lookback_bars": 20},
                }
            )

    def test_source_ignored(self):
        """macro_trend doesn't use source; BaseBlock accepts it but runtime ignores it."""
        b = MacroTrendBlock.model_validate(
            {
                "type": "macro_trend",
                "params": {"series_id": "SPX", "direction": "up", "lookback_bars": 10},
            }
        )
        assert b.source is None

    def test_lookback_too_small(self):
        with pytest.raises(ValidationError):
            MacroTrendBlock.model_validate(
                {
                    "type": "macro_trend",
                    "params": {"series_id": "DXY", "direction": "up", "lookback_bars": 1},
                }
            )

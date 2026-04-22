from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.strategies.blocks.context import REGIMES, NewsBlackoutBlock, RegimeBlock


class TestRegime:
    def test_happy_path(self):
        b = RegimeBlock.model_validate(
            {"type": "regime", "params": {"allowed": ["trending_up", "range_hi_vol"]}}
        )
        assert "trending_up" in b.params.allowed

    def test_regimes_locked_v1_set(self):
        assert set(REGIMES) == {
            "trending_up",
            "trending_down",
            "range_lo_vol",
            "range_hi_vol",
            "vol_spike",
        }

    def test_empty_allowed(self):
        with pytest.raises(ValidationError):
            RegimeBlock.model_validate({"type": "regime", "params": {"allowed": []}})

    def test_unknown_regime(self):
        with pytest.raises(ValidationError):
            RegimeBlock.model_validate(
                {"type": "regime", "params": {"allowed": ["mooning"]}}
            )

    def test_duplicates_allowed(self):
        """Duplicates in the allowed list are permitted — the runtime uses set membership."""
        RegimeBlock.model_validate(
            {"type": "regime", "params": {"allowed": ["trending_up", "trending_up"]}}
        )


class TestNewsBlackout:
    def test_happy_path(self):
        b = NewsBlackoutBlock.model_validate(
            {
                "type": "news_blackout",
                "params": {"minutes_before": 15, "minutes_after": 30, "impact_min": "high"},
            }
        )
        assert b.params.minutes_before == 15
        assert b.params.impact_min == "high"

    def test_minimal(self):
        b = NewsBlackoutBlock.model_validate(
            {
                "type": "news_blackout",
                "params": {"minutes_before": 0, "impact_min": "low"},
            }
        )
        assert b.params.minutes_after == 0

    def test_negative_minutes_before(self):
        with pytest.raises(ValidationError):
            NewsBlackoutBlock.model_validate(
                {
                    "type": "news_blackout",
                    "params": {"minutes_before": -5, "impact_min": "high"},
                }
            )

    def test_negative_minutes_after(self):
        with pytest.raises(ValidationError):
            NewsBlackoutBlock.model_validate(
                {
                    "type": "news_blackout",
                    "params": {"minutes_before": 5, "minutes_after": -1, "impact_min": "high"},
                }
            )

    def test_bad_impact_level(self):
        with pytest.raises(ValidationError):
            NewsBlackoutBlock.model_validate(
                {
                    "type": "news_blackout",
                    "params": {"minutes_before": 0, "impact_min": "critical"},
                }
            )

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.strategies.blocks.cross_asset import RelativeStrengthBlock


class TestRelativeStrength:
    def test_happy_path_with_explicit_source(self):
        b = RelativeStrengthBlock.model_validate(
            {
                "type": "relative_strength",
                "source": "SOLUSDT",
                "params": {"vs": "BTCUSDT", "lookback": 20, "min_ratio": 1.02},
            }
        )
        assert b.params.vs == "BTCUSDT"
        assert b.params.min_ratio == 1.02

    def test_vs_equal_to_source_rejected(self):
        with pytest.raises(ValidationError, match="vs"):
            RelativeStrengthBlock.model_validate(
                {
                    "type": "relative_strength",
                    "source": "SOLUSDT",
                    "params": {"vs": "SOLUSDT", "lookback": 20, "min_ratio": 1.0},
                }
            )

    def test_min_ratio_non_positive(self):
        with pytest.raises(ValidationError):
            RelativeStrengthBlock.model_validate(
                {
                    "type": "relative_strength",
                    "params": {"vs": "BTCUSDT", "lookback": 20, "min_ratio": 0},
                }
            )

    def test_lookback_too_small(self):
        with pytest.raises(ValidationError):
            RelativeStrengthBlock.model_validate(
                {
                    "type": "relative_strength",
                    "params": {"vs": "BTCUSDT", "lookback": 1, "min_ratio": 1.0},
                }
            )

    def test_vs_invalid_symbol(self):
        with pytest.raises(ValidationError):
            RelativeStrengthBlock.model_validate(
                {
                    "type": "relative_strength",
                    "params": {"vs": "btcusdt", "lookback": 20, "min_ratio": 1.0},
                }
            )

    def test_vs_source_default_accepted_when_different(self):
        """When source omits, the strategy-level asset resolves it — here we just check no intrinsic error."""
        b = RelativeStrengthBlock.model_validate(
            {
                "type": "relative_strength",
                "params": {"vs": "BTCUSDT", "lookback": 20, "min_ratio": 1.0},
            }
        )
        assert b.source is None

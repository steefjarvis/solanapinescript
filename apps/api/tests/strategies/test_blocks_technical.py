from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.strategies.blocks.technical import (
    BbWidthZscoreBlock,
    BreakoutBlock,
    EmaAlignmentBlock,
    RsiRangeBlock,
    VolumeSpikeBlock,
)


class TestEmaAlignment:
    def test_happy_path(self):
        b = EmaAlignmentBlock.model_validate(
            {"type": "ema_alignment", "params": {"fast": 21, "slow": 50, "direction": "up"}}
        )
        assert b.params.fast == 21
        assert b.params.direction == "up"

    def test_fast_must_be_less_than_slow(self):
        with pytest.raises(ValidationError, match="fast"):
            EmaAlignmentBlock.model_validate(
                {
                    "type": "ema_alignment",
                    "params": {"fast": 50, "slow": 50, "direction": "up"},
                }
            )

    @pytest.mark.parametrize("fast,slow", [(1, 10), (0, 10), (-5, 10)])
    def test_fast_lower_bound(self, fast, slow):
        with pytest.raises(ValidationError):
            EmaAlignmentBlock.model_validate(
                {
                    "type": "ema_alignment",
                    "params": {"fast": fast, "slow": slow, "direction": "up"},
                }
            )

    def test_bad_direction(self):
        with pytest.raises(ValidationError):
            EmaAlignmentBlock.model_validate(
                {"type": "ema_alignment", "params": {"fast": 9, "slow": 21, "direction": "sideways"}}
            )


class TestRsiRange:
    def test_happy_path_defaults(self):
        b = RsiRangeBlock.model_validate(
            {"type": "rsi_range", "params": {"min": 40, "max": 70}}
        )
        assert b.params.period == 14

    def test_min_must_be_less_than_max(self):
        with pytest.raises(ValidationError, match="min"):
            RsiRangeBlock.model_validate(
                {"type": "rsi_range", "params": {"min": 70, "max": 70}}
            )

    @pytest.mark.parametrize("mn,mx", [(-1, 70), (40, 101), (40, 200)])
    def test_bounds(self, mn, mx):
        with pytest.raises(ValidationError):
            RsiRangeBlock.model_validate(
                {"type": "rsi_range", "params": {"min": mn, "max": mx}}
            )


class TestBreakout:
    def test_happy_path(self):
        b = BreakoutBlock.model_validate(
            {"type": "breakout", "params": {"lookback_bars": 20, "direction": "up"}}
        )
        assert b.params.lookback_bars == 20

    def test_lookback_too_small(self):
        with pytest.raises(ValidationError):
            BreakoutBlock.model_validate(
                {"type": "breakout", "params": {"lookback_bars": 1, "direction": "up"}}
            )


class TestVolumeSpike:
    def test_happy_path_defaults(self):
        b = VolumeSpikeBlock.model_validate(
            {"type": "volume_spike", "params": {"factor": 2.0}}
        )
        assert b.params.period == 20
        assert b.params.factor == 2.0

    @pytest.mark.parametrize("f", [1.0, 0.5, 0])
    def test_factor_must_exceed_one(self, f):
        with pytest.raises(ValidationError):
            VolumeSpikeBlock.model_validate(
                {"type": "volume_spike", "params": {"factor": f}}
            )


class TestBbWidthZscore:
    def test_happy_path_with_lt(self):
        b = BbWidthZscoreBlock.model_validate(
            {"type": "bb_width_zscore", "params": {"lt": -1.0}}
        )
        assert b.params.lt == -1.0
        assert b.params.gt is None
        assert b.params.period == 20
        assert b.params.zscore_lookback == 100

    def test_happy_path_with_gt(self):
        b = BbWidthZscoreBlock.model_validate(
            {"type": "bb_width_zscore", "params": {"gt": 2.0}}
        )
        assert b.params.gt == 2.0
        assert b.params.lt is None

    def test_neither_lt_nor_gt(self):
        with pytest.raises(ValidationError, match="exactly one of lt/gt"):
            BbWidthZscoreBlock.model_validate(
                {"type": "bb_width_zscore", "params": {}}
            )

    def test_both_lt_and_gt(self):
        with pytest.raises(ValidationError, match="exactly one of lt/gt"):
            BbWidthZscoreBlock.model_validate(
                {"type": "bb_width_zscore", "params": {"lt": -1, "gt": 2}}
            )

    def test_period_too_small(self):
        with pytest.raises(ValidationError):
            BbWidthZscoreBlock.model_validate(
                {"type": "bb_width_zscore", "params": {"period": 4, "lt": -1}}
            )

    def test_zscore_lookback_too_small(self):
        with pytest.raises(ValidationError):
            BbWidthZscoreBlock.model_validate(
                {"type": "bb_width_zscore", "params": {"zscore_lookback": 10, "lt": -1}}
            )

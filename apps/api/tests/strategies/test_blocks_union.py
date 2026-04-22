from __future__ import annotations

import pytest
from pydantic import TypeAdapter, ValidationError

from src.strategies.blocks import BLOCK_TYPES, Block

B = TypeAdapter(Block)


class TestBlockUnion:
    def test_all_10_types_listed(self):
        assert set(BLOCK_TYPES) == {
            "ema_alignment",
            "rsi_range",
            "breakout",
            "volume_spike",
            "bb_width_zscore",
            "relative_strength",
            "funding_threshold",
            "macro_trend",
            "regime",
            "news_blackout",
        }

    def test_dispatches_to_correct_model(self):
        b = B.validate_python(
            {"type": "rsi_range", "params": {"min": 40, "max": 70}}
        )
        from src.strategies.blocks.technical import RsiRangeBlock
        assert isinstance(b, RsiRangeBlock)

    def test_unknown_type_errors_helpfully(self):
        with pytest.raises(ValidationError) as exc:
            B.validate_python({"type": "not_a_block", "params": {}})
        msg = str(exc.value).lower()
        assert "not_a_block" in msg or "discriminator" in msg

    def test_missing_type(self):
        with pytest.raises(ValidationError, match="type"):
            B.validate_python({"params": {}})

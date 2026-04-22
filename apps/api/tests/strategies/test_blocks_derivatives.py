from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.strategies.blocks.derivatives import FundingThresholdBlock


class TestFundingThreshold:
    def test_happy_path_gt(self):
        b = FundingThresholdBlock.model_validate(
            {"type": "funding_threshold", "params": {"gt": 0.0005, "consecutive": 3}}
        )
        assert b.params.gt == 0.0005
        assert b.params.lt is None
        assert b.params.consecutive == 3

    def test_happy_path_lt_default_consecutive(self):
        b = FundingThresholdBlock.model_validate(
            {"type": "funding_threshold", "params": {"lt": -0.0005}}
        )
        assert b.params.lt == -0.0005
        assert b.params.consecutive == 1

    def test_neither_gt_nor_lt(self):
        with pytest.raises(ValidationError, match="exactly one of gt/lt"):
            FundingThresholdBlock.model_validate(
                {"type": "funding_threshold", "params": {}}
            )

    def test_both_gt_and_lt(self):
        with pytest.raises(ValidationError, match="exactly one of gt/lt"):
            FundingThresholdBlock.model_validate(
                {"type": "funding_threshold", "params": {"gt": 0.0001, "lt": -0.0001}}
            )

    @pytest.mark.parametrize("c", [0, -1])
    def test_consecutive_too_small(self, c):
        with pytest.raises(ValidationError):
            FundingThresholdBlock.model_validate(
                {"type": "funding_threshold", "params": {"gt": 0.0001, "consecutive": c}}
            )

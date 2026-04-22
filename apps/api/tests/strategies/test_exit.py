from __future__ import annotations

import pytest
from pydantic import TypeAdapter, ValidationError

from src.strategies.exit import StopLoss


SL = TypeAdapter(StopLoss)


class TestStopLossHappyPath:
    def test_atr_minimal(self):
        sl = SL.validate_python({"type": "atr", "params": {"period": 14, "mult": 1.5}})
        assert sl.type == "atr"
        assert sl.params.mult == 1.5
        assert sl.params.tf is None

    def test_atr_with_tf(self):
        sl = SL.validate_python(
            {"type": "atr", "params": {"period": 14, "mult": 2.0, "tf": "4h"}}
        )
        assert sl.params.tf == "4h"

    def test_fixed_pct(self):
        sl = SL.validate_python({"type": "fixed_pct", "params": {"value": 1.5}})
        assert sl.type == "fixed_pct"
        assert sl.params.value == 1.5

    def test_swing(self):
        sl = SL.validate_python({"type": "swing", "params": {"lookback_bars": 10}})
        assert sl.type == "swing"
        assert sl.params.lookback_bars == 10


class TestStopLossErrors:
    def test_unknown_type(self):
        with pytest.raises(ValidationError):
            SL.validate_python({"type": "parabolic", "params": {}})

    def test_missing_type(self):
        with pytest.raises(ValidationError):
            SL.validate_python({"params": {"period": 14, "mult": 1.5}})

    @pytest.mark.parametrize("mult", [0, -0.5])
    def test_atr_mult_must_be_positive(self, mult):
        with pytest.raises(ValidationError):
            SL.validate_python({"type": "atr", "params": {"period": 14, "mult": mult}})

    @pytest.mark.parametrize("p", [0, 1])
    def test_atr_period_too_small(self, p):
        with pytest.raises(ValidationError):
            SL.validate_python({"type": "atr", "params": {"period": p, "mult": 1.5}})

    def test_atr_bad_tf(self):
        with pytest.raises(ValidationError):
            SL.validate_python(
                {"type": "atr", "params": {"period": 14, "mult": 1.5, "tf": "2h"}}
            )

    @pytest.mark.parametrize("v", [0, -1.0])
    def test_fixed_pct_value_must_be_positive(self, v):
        with pytest.raises(ValidationError):
            SL.validate_python({"type": "fixed_pct", "params": {"value": v}})

    @pytest.mark.parametrize("lb", [0, 1])
    def test_swing_lookback_too_small(self, lb):
        with pytest.raises(ValidationError):
            SL.validate_python({"type": "swing", "params": {"lookback_bars": lb}})

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError, match="[Ee]xtra"):
            SL.validate_python(
                {"type": "atr", "params": {"period": 14, "mult": 1.5}, "zzz": 1}
            )

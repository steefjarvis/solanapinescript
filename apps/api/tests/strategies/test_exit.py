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


from src.strategies.exit import Exit  # noqa: E402


class TestTakeProfitHappyPath:
    def test_single_full_close(self):
        e = Exit.model_validate(
            {
                "stop_loss": {"type": "atr", "params": {"period": 14, "mult": 1.5}},
                "take_profit": [{"r_multiple": 2.0, "close_pct": 100}],
            }
        )
        assert len(e.take_profit) == 1
        assert e.take_profit[0].trail is False

    def test_two_levels_split_50_50(self):
        e = Exit.model_validate(
            {
                "stop_loss": {"type": "atr", "params": {"period": 14, "mult": 1.5}},
                "take_profit": [
                    {"r_multiple": 1.5, "close_pct": 50},
                    {"r_multiple": 3.0, "close_pct": 50},
                ],
            }
        )
        assert [tp.r_multiple for tp in e.take_profit] == [1.5, 3.0]

    def test_last_level_trails_with_remainder(self):
        e = Exit.model_validate(
            {
                "stop_loss": {"type": "atr", "params": {"period": 14, "mult": 1.5}},
                "take_profit": [
                    {"r_multiple": 1.5, "close_pct": 50},
                    {"r_multiple": 3.0, "close_pct": 30, "trail": True},
                ],
            }
        )
        assert e.take_profit[-1].trail is True

    def test_with_time_stop_and_break_even(self):
        e = Exit.model_validate(
            {
                "stop_loss": {"type": "atr", "params": {"period": 14, "mult": 1.5}},
                "take_profit": [{"r_multiple": 2.0, "close_pct": 100}],
                "time_stop": {"bars": 24},
                "break_even": {"after_r": 1.0},
            }
        )
        assert e.time_stop and e.time_stop.bars == 24
        assert e.break_even and e.break_even.after_r == 1.0


class TestTakeProfitErrors:
    def _exit(self, tp_list):
        return {
            "stop_loss": {"type": "atr", "params": {"period": 14, "mult": 1.5}},
            "take_profit": tp_list,
        }

    def test_empty_list(self):
        with pytest.raises(ValidationError, match="take_profit"):
            Exit.model_validate(self._exit([]))

    def test_close_pct_sum_over_100(self):
        with pytest.raises(ValidationError, match="close_pct"):
            Exit.model_validate(
                self._exit(
                    [
                        {"r_multiple": 1.0, "close_pct": 60},
                        {"r_multiple": 2.0, "close_pct": 60},
                    ]
                )
            )

    def test_close_pct_sum_under_100_without_trail(self):
        with pytest.raises(ValidationError, match="close_pct"):
            Exit.model_validate(
                self._exit(
                    [
                        {"r_multiple": 1.0, "close_pct": 30},
                        {"r_multiple": 2.0, "close_pct": 30},
                    ]
                )
            )

    def test_close_pct_under_100_with_trail_on_last_ok(self):
        Exit.model_validate(
            self._exit(
                [
                    {"r_multiple": 1.0, "close_pct": 30},
                    {"r_multiple": 2.0, "close_pct": 30, "trail": True},
                ]
            )
        )

    def test_r_multiple_not_strictly_increasing(self):
        with pytest.raises(ValidationError, match="r_multiple"):
            Exit.model_validate(
                self._exit(
                    [
                        {"r_multiple": 2.0, "close_pct": 50},
                        {"r_multiple": 2.0, "close_pct": 50},
                    ]
                )
            )

    def test_trail_on_non_last_level(self):
        with pytest.raises(ValidationError, match="trail"):
            Exit.model_validate(
                self._exit(
                    [
                        {"r_multiple": 1.0, "close_pct": 50, "trail": True},
                        {"r_multiple": 2.0, "close_pct": 50},
                    ]
                )
            )

    @pytest.mark.parametrize("pct", [0, -10, 101])
    def test_close_pct_out_of_range(self, pct):
        with pytest.raises(ValidationError):
            Exit.model_validate(self._exit([{"r_multiple": 1.0, "close_pct": pct}]))

    @pytest.mark.parametrize("r", [0, -1.0])
    def test_r_multiple_non_positive(self, r):
        with pytest.raises(ValidationError):
            Exit.model_validate(self._exit([{"r_multiple": r, "close_pct": 100}]))


class TestTimeStopAndBreakEvenErrors:
    def _exit(self, extra):
        return {
            "stop_loss": {"type": "atr", "params": {"period": 14, "mult": 1.5}},
            "take_profit": [{"r_multiple": 2.0, "close_pct": 100}],
            **extra,
        }

    def test_time_stop_bars_too_small(self):
        with pytest.raises(ValidationError):
            Exit.model_validate(self._exit({"time_stop": {"bars": 0}}))

    def test_break_even_after_r_non_positive(self):
        with pytest.raises(ValidationError):
            Exit.model_validate(self._exit({"break_even": {"after_r": 0}}))

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError, match="[Ee]xtra"):
            Exit.model_validate(self._exit({"foo": 1}))

from __future__ import annotations

import pytest

from src.strategies.common import TIMEFRAMES, compare_timeframes, is_valid_symbol


class TestTimeframes:
    def test_ordered_enum(self):
        assert TIMEFRAMES == ("1m", "5m", "15m", "1h", "4h", "1d")

    def test_compare_equal(self):
        assert compare_timeframes("1h", "1h") == 0

    def test_compare_less_than(self):
        assert compare_timeframes("15m", "1h") < 0

    def test_compare_greater_than(self):
        assert compare_timeframes("4h", "15m") > 0

    def test_compare_rejects_unknown_left(self):
        with pytest.raises(ValueError, match="unknown timeframe"):
            compare_timeframes("2h", "1h")

    def test_compare_rejects_unknown_right(self):
        with pytest.raises(ValueError, match="unknown timeframe"):
            compare_timeframes("1h", "2h")


class TestSymbol:
    @pytest.mark.parametrize("s", ["SOLUSDT", "BTCUSDT", "ETH1INCH"])
    def test_valid_symbols(self, s):
        assert is_valid_symbol(s)

    @pytest.mark.parametrize("s", ["solusdt", "SOL-USDT", "SOL/USDT", "SOLUSDT.P", "", "SOL USDT"])
    def test_invalid_symbols(self, s):
        assert not is_valid_symbol(s)

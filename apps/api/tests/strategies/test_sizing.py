from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.strategies.sizing import Sizing


class TestSizingHappyPath:
    def test_minimal(self):
        s = Sizing(risk_pct=1.0, max_leverage=5)
        assert s.risk_pct == 1.0
        assert s.max_leverage == 5
        assert s.max_notional_pct_equity is None

    def test_with_notional_cap(self):
        s = Sizing(risk_pct=0.5, max_leverage=3, max_notional_pct_equity=50)
        assert s.max_notional_pct_equity == 50

    @pytest.mark.parametrize("r", [0.25, 1.0, 2.0])
    def test_risk_pct_bounds_inclusive(self, r):
        Sizing(risk_pct=r, max_leverage=5)

    @pytest.mark.parametrize("lev", [1, 5, 10])
    def test_leverage_bounds_inclusive(self, lev):
        Sizing(risk_pct=1.0, max_leverage=lev)


class TestSizingErrors:
    @pytest.mark.parametrize("r", [0.0, 0.24, 2.01, 5.0, -1.0])
    def test_risk_pct_out_of_range(self, r):
        with pytest.raises(ValidationError):
            Sizing(risk_pct=r, max_leverage=5)

    @pytest.mark.parametrize("lev", [0, 11, 20, -1])
    def test_leverage_out_of_range(self, lev):
        with pytest.raises(ValidationError):
            Sizing(risk_pct=1.0, max_leverage=lev)

    def test_leverage_must_be_int(self):
        with pytest.raises(ValidationError):
            Sizing(risk_pct=1.0, max_leverage=3.5)  # type: ignore[arg-type]

    @pytest.mark.parametrize("n", [0, 0.0, -1, 501])
    def test_notional_cap_out_of_range(self, n):
        with pytest.raises(ValidationError):
            Sizing(risk_pct=1.0, max_leverage=5, max_notional_pct_equity=n)

    def test_extra_field_forbidden(self):
        with pytest.raises(ValidationError, match="[Ee]xtra"):
            Sizing(risk_pct=1.0, max_leverage=5, foo=1)  # type: ignore[call-arg]

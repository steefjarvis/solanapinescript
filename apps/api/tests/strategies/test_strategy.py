from __future__ import annotations

import copy

import pytest
from pydantic import ValidationError

from src.strategies.schema import StrategyConfig


class TestHappyPath:
    def test_minimal(self, minimal_strategy):
        s = StrategyConfig.model_validate(minimal_strategy)
        assert s.schema_version == 1
        assert s.asset == "SOLUSDT"
        assert s.timeframe == "1h"
        assert len(s.entry.setups) == 1

    def test_two_setups_long_and_short(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["entry"]["setups"].append(
            {
                "name": "secondary",
                "side": "short",
                "all_of": [
                    {
                        "type": "rsi_range",
                        "params": {"min": 70, "max": 95},
                    }
                ],
                "filters": [],
            }
        )
        parsed = StrategyConfig.model_validate(s)
        assert [setup.side for setup in parsed.entry.setups] == ["long", "short"]


class TestStructuralErrors:
    @pytest.mark.parametrize(
        "key", ["schema_version", "asset", "timeframe", "entry", "exit", "sizing"]
    )
    def test_missing_required_key(self, minimal_strategy, key):
        s = copy.deepcopy(minimal_strategy)
        del s[key]
        with pytest.raises(ValidationError):
            StrategyConfig.model_validate(s)

    def test_empty_setups(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["entry"]["setups"] = []
        with pytest.raises(ValidationError, match="setups"):
            StrategyConfig.model_validate(s)

    def test_duplicate_setup_names(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["entry"]["setups"].append(copy.deepcopy(s["entry"]["setups"][0]))
        with pytest.raises(ValidationError, match="[Dd]uplicate"):
            StrategyConfig.model_validate(s)

    def test_empty_setup_name(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["entry"]["setups"][0]["name"] = ""
        with pytest.raises(ValidationError):
            StrategyConfig.model_validate(s)

    def test_empty_all_of(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["entry"]["setups"][0]["all_of"] = []
        with pytest.raises(ValidationError, match="all_of"):
            StrategyConfig.model_validate(s)

    def test_bad_asset_format(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["asset"] = "SOLUSDT.P"
        with pytest.raises(ValidationError):
            StrategyConfig.model_validate(s)

    def test_bad_timeframe(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["timeframe"] = "2h"
        with pytest.raises(ValidationError):
            StrategyConfig.model_validate(s)

    def test_meta_name_required(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["meta"] = {}
        with pytest.raises(ValidationError):
            StrategyConfig.model_validate(s)

    def test_meta_name_empty_rejected(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["meta"]["name"] = ""
        with pytest.raises(ValidationError):
            StrategyConfig.model_validate(s)

    def test_extra_top_level_field(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["zzz"] = True
        with pytest.raises(ValidationError, match="[Ee]xtra"):
            StrategyConfig.model_validate(s)

    def test_block_tf_below_strategy_timeframe(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["entry"]["setups"][0]["all_of"][0]["tf"] = "5m"
        with pytest.raises(ValidationError, match="[Tt]imeframe"):
            StrategyConfig.model_validate(s)

    def test_block_tf_equal_strategy_timeframe_ok(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["entry"]["setups"][0]["all_of"][0]["tf"] = "1h"
        StrategyConfig.model_validate(s)

    def test_block_tf_above_strategy_timeframe_ok(self, minimal_strategy):
        s = copy.deepcopy(minimal_strategy)
        s["entry"]["setups"][0]["all_of"][0]["tf"] = "4h"
        StrategyConfig.model_validate(s)

    def test_relative_strength_vs_equals_strategy_asset(self, minimal_strategy):
        """When the RS block has no explicit source, the strategy asset is used;
        params.vs must still differ from that defaulted source."""
        s = copy.deepcopy(minimal_strategy)
        s["entry"]["setups"][0]["all_of"] = [
            {
                "type": "relative_strength",
                "params": {"vs": "SOLUSDT", "lookback": 20, "min_ratio": 1.0},
            }
        ]
        with pytest.raises(ValidationError, match="vs"):
            StrategyConfig.model_validate(s)

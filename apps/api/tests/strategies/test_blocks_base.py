from __future__ import annotations

from typing import Literal

import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from src.strategies.blocks.base import BaseBlock


class DummyParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    n: int = Field(ge=1)


class DummyBlock(BaseBlock):
    type: Literal["dummy"]
    params: DummyParams


class TestBaseBlock:
    def test_minimal(self):
        b = DummyBlock.model_validate({"type": "dummy", "params": {"n": 5}})
        assert b.type == "dummy"
        assert b.tf is None
        assert b.source is None

    def test_with_tf_and_source(self):
        b = DummyBlock.model_validate(
            {"type": "dummy", "tf": "4h", "source": "BTCUSDT", "params": {"n": 5}}
        )
        assert b.tf == "4h"
        assert b.source == "BTCUSDT"

    def test_invalid_tf(self):
        with pytest.raises(ValidationError):
            DummyBlock.model_validate(
                {"type": "dummy", "tf": "2h", "params": {"n": 5}}
            )

    @pytest.mark.parametrize("sym", ["solusdt", "SOL-USDT", "SOLUSDT.P", ""])
    def test_invalid_source(self, sym):
        with pytest.raises(ValidationError):
            DummyBlock.model_validate(
                {"type": "dummy", "source": sym, "params": {"n": 5}}
            )

    def test_extra_top_level_forbidden(self):
        with pytest.raises(ValidationError, match="[Ee]xtra"):
            DummyBlock.model_validate(
                {"type": "dummy", "foo": 1, "params": {"n": 5}}
            )

    def test_extra_params_forbidden(self):
        with pytest.raises(ValidationError, match="[Ee]xtra"):
            DummyBlock.model_validate(
                {"type": "dummy", "params": {"n": 5, "foo": 1}}
            )

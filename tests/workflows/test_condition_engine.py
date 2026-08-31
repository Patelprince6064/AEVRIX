"""Tests for ConditionEngine and ConditionEvaluator."""
import pytest
import asyncio
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock

from backend.app.workflows.conditions import ConditionEngine, ConditionEvaluator
from backend.app.workflows.definition import ConditionConfig


def _mock_settings():
    settings = MagicMock()
    settings.MAX_CONDITION_CHECKS_PER_HOUR = 60
    return settings


def _condition(condition_type: str = "equals", target: str = "test_target", value=None, **kwargs) -> ConditionConfig:
    return ConditionConfig(
        condition_type=condition_type,
        target=target,
        value=value if value is not None else "expected",
        **kwargs,
    )


class TestConditionEvaluator:
    def test_condition_equals(self):
        cond = _condition(condition_type="equals", value="hello")
        assert ConditionEvaluator.evaluate(cond, "hello") is True
        assert ConditionEvaluator.evaluate(cond, "world") is False

    def test_condition_not_equals(self):
        cond = _condition(condition_type="not_equals", value="hello")
        assert ConditionEvaluator.evaluate(cond, "world") is True
        assert ConditionEvaluator.evaluate(cond, "hello") is False

    def test_condition_greater_than(self):
        cond = _condition(condition_type="greater_than", value=50)
        assert ConditionEvaluator.evaluate(cond, 60) is True
        assert ConditionEvaluator.evaluate(cond, 40) is False
        assert ConditionEvaluator.evaluate(cond, 50) is False

    def test_condition_less_than(self):
        cond = _condition(condition_type="less_than", value=50)
        assert ConditionEvaluator.evaluate(cond, 40) is True
        assert ConditionEvaluator.evaluate(cond, 60) is False
        assert ConditionEvaluator.evaluate(cond, 50) is False

    def test_condition_greater_than_non_numeric(self):
        cond = _condition(condition_type="greater_than", value=50)
        assert ConditionEvaluator.evaluate(cond, "not_a_number") is False

    def test_condition_less_than_non_numeric(self):
        cond = _condition(condition_type="less_than", value=50)
        assert ConditionEvaluator.evaluate(cond, "not_a_number") is False

    def test_condition_contains(self):
        cond = _condition(condition_type="contains", value="ell")
        assert ConditionEvaluator.evaluate(cond, "hello") is True
        assert ConditionEvaluator.evaluate(cond, "world") is False

    def test_condition_contains_none_value(self):
        cond = _condition(condition_type="contains", value="test")
        assert ConditionEvaluator.evaluate(cond, None) is False

    def test_condition_not_contains(self):
        cond = _condition(condition_type="not_contains", value="xyz")
        assert ConditionEvaluator.evaluate(cond, "hello") is True
        assert ConditionEvaluator.evaluate(cond, "xyz") is False

    def test_condition_changed(self):
        cond = _condition(condition_type="changed", value="new_val")
        previous = {"value": "old_val"}
        assert ConditionEvaluator.evaluate(cond, "new_val", previous) is True
        assert ConditionEvaluator.evaluate(cond, "old_val", previous) is False

    def test_condition_changed_no_previous(self):
        cond = _condition(condition_type="changed", value="anything")
        assert ConditionEvaluator.evaluate(cond, "anything", None) is True

    def test_condition_appeared(self):
        cond = _condition(condition_type="appeared", value="new")
        assert ConditionEvaluator.evaluate(cond, "new", None) is True
        assert ConditionEvaluator.evaluate(cond, "new", {"value": "old"}) is False

    def test_condition_disappeared(self):
        cond = _condition(condition_type="disappeared", value=None)
        assert ConditionEvaluator.evaluate(cond, None, {"value": "old"}) is True
        assert ConditionEvaluator.evaluate(cond, "still_here", {"value": "old"}) is False

    def test_condition_threshold_crossed(self):
        cond = _condition(condition_type="threshold_crossed", value=50)
        previous_below = {"value": 30}
        previous_above = {"value": 70}
        assert ConditionEvaluator.evaluate(cond, 60, previous_below) is True
        assert ConditionEvaluator.evaluate(cond, 40, previous_above) is True
        assert ConditionEvaluator.evaluate(cond, 60, previous_above) is False

    def test_condition_threshold_crossed_no_previous(self):
        cond = _condition(condition_type="threshold_crossed", value=50)
        assert ConditionEvaluator.evaluate(cond, 60, None) is False

    def test_condition_new_item(self):
        cond = _condition(condition_type="new_item", value=["a", "b", "c"])
        previous = {"items": ["a"]}
        assert ConditionEvaluator.evaluate(cond, ["a", "b", "c"], previous) is True
        assert ConditionEvaluator.evaluate(cond, ["a"], previous) is False

    def test_condition_new_item_no_previous(self):
        cond = _condition(condition_type="new_item", value=["a"])
        assert ConditionEvaluator.evaluate(cond, ["a"], None) is True

    def test_condition_status_changed(self):
        cond = _condition(condition_type="status_changed", value="error")
        previous = {"value": "ok"}
        assert ConditionEvaluator.evaluate(cond, "error", previous) is True
        assert ConditionEvaluator.evaluate(cond, "ok", previous) is False

    def test_condition_unknown_type(self):
        cond = _condition(condition_type="nonexistent_type", value="x")
        assert ConditionEvaluator.evaluate(cond, "x") is False


@pytest.mark.asyncio
class TestConditionEngine:
    @pytest.fixture
    def engine(self):
        return ConditionEngine(settings=_mock_settings())

    async def test_condition_debouncing(self, engine):
        cond = _condition(condition_type="equals", value="hello", debounce_minutes=30, check_interval_minutes=0)
        # First trigger should succeed
        result1 = await engine.check_condition(cond, "hello")
        assert result1["triggered"] is True

        # Second trigger immediately should be debounced
        result2 = await engine.check_condition(cond, "hello")
        assert result2["triggered"] is False
        assert result2["reason"] == "debounce_active"

    async def test_condition_debouncing_allows_after_window(self, engine):
        cond = _condition(condition_type="equals", value="hello", debounce_minutes=0, check_interval_minutes=0)
        result1 = await engine.check_condition(cond, "hello")
        assert result1["triggered"] is True

        # With 0 debounce, next check should pass debounce
        result2 = await engine.check_condition(cond, "hello")
        assert result2["triggered"] is True

    async def test_condition_rate_limiting(self, engine):
        cond = _condition(condition_type="equals", value="a", check_interval_minutes=0)
        engine.settings.MAX_CONDITION_CHECKS_PER_HOUR = 2

        r1 = await engine.check_condition(cond, "a")
        assert r1["triggered"] is True
        r2 = await engine.check_condition(cond, "b")
        # "b" != "a" so condition not met, but still counts as a check
        assert r2["triggered"] is False
        r3 = await engine.check_condition(cond, "a")
        # Third check should hit rate limit
        assert r3["triggered"] is False
        assert r3["reason"] == "rate_limit_exceeded"

    async def test_should_check(self, engine):
        assert await engine.should_check("cond1", check_interval_minutes=15) is True

        engine._last_check_times["cond1"] = datetime.now(tz=timezone.utc)
        assert await engine.should_check("cond1", check_interval_minutes=15) is False

    async def test_should_trigger(self, engine):
        assert await engine.should_trigger("cond1", debounce_minutes=30) is True

        engine._last_triggered_times["cond1"] = datetime.now(tz=timezone.utc)
        assert await engine.should_trigger("cond1", debounce_minutes=30) is False

    async def test_check_workflow_conditions(self, engine):
        conditions = [
            _condition(condition_type="equals", target="a", value="val_a"),
            _condition(condition_type="equals", target="b", value="val_b"),
        ]

        async def get_value(target):
            return {"a": "val_a", "b": "val_b"}[target]

        result = await engine.check_workflow_conditions(conditions, get_value)
        assert result["all_met"] is True
        assert len(result["results"]) == 2

    async def test_check_workflow_conditions_one_fails(self, engine):
        conditions = [
            _condition(condition_type="equals", target="a", value="val_a"),
            _condition(condition_type="equals", target="b", value="val_b"),
        ]

        async def get_value(target):
            return {"a": "val_a", "b": "WRONG"}[target]

        result = await engine.check_workflow_conditions(conditions, get_value)
        assert result["all_met"] is False

    async def test_check_workflow_conditions_empty(self, engine):
        result = await engine.check_workflow_conditions([], lambda t: None)
        assert result["all_met"] is True
        assert result["results"] == []

    async def test_check_workflow_conditions_exception(self, engine):
        conditions = [_condition(condition_type="equals", target="err", value="x")]

        async def get_value(target):
            raise RuntimeError("fetch failed")

        result = await engine.check_workflow_conditions(conditions, get_value)
        assert result["all_met"] is False
        assert "error" in result["results"][0]

    async def test_get_check_stats(self, engine):
        cond = _condition(condition_type="equals", value="test", check_interval_minutes=0)
        await engine.check_condition(cond, "test")
        stats = engine.get_check_stats()
        assert stats["total_conditions_checked"] >= 1
        assert stats["total_triggers_fired"] >= 1

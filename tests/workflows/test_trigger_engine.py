"""Tests for TriggerEngine schedule calculation and trigger utilities."""
import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock

from backend.app.workflows.triggers import TriggerEngine
from backend.app.workflows.definition import TriggerConfig, TriggerType, ScheduleFrequency


def _mock_settings():
    settings = MagicMock()
    settings.SCHEDULER_POLL_INTERVAL = 30.0
    settings.WORKFLOW_HEARTBEAT_TIMEOUT = 120.0
    settings.MAX_WORKFLOW_RETRIES = 3
    return settings


def _trigger(**kwargs) -> TriggerConfig:
    defaults = {"type": TriggerType.SCHEDULE, "schedule_frequency": ScheduleFrequency.DAILY, "schedule_time": "08:00"}
    defaults.update(kwargs)
    return TriggerConfig(**defaults)


class TestTriggerEngine:
    @pytest.fixture
    def engine(self):
        return TriggerEngine(settings=_mock_settings())

    def test_next_run_daily(self, engine):
        trigger = _trigger(schedule_frequency=ScheduleFrequency.DAILY, schedule_time="08:00")
        now = datetime(2026, 3, 15, 6, 30, tzinfo=timezone.utc)
        result = engine.calculate_next_run(trigger, reference_time=now)
        assert result is not None
        assert result.hour == 8
        assert result.minute == 0
        assert result > now

    def test_next_run_daily_already_past(self, engine):
        trigger = _trigger(schedule_frequency=ScheduleFrequency.DAILY, schedule_time="08:00")
        now = datetime(2026, 3, 15, 10, 0, tzinfo=timezone.utc)
        result = engine.calculate_next_run(trigger, reference_time=now)
        assert result is not None
        assert result.day == now.day + 1
        assert result.hour == 8

    def test_next_run_weekly(self, engine):
        trigger = _trigger(
            schedule_frequency=ScheduleFrequency.WEEKLY,
            schedule_day="friday",
            schedule_time="09:00",
        )
        # Wednesday March 11, 2026
        now = datetime(2026, 3, 11, 10, 0, tzinfo=timezone.utc)
        result = engine.calculate_next_run(trigger, reference_time=now)
        assert result is not None
        assert result.weekday() == 4  # Friday
        assert result.hour == 9
        assert result > now

    def test_next_run_monthly(self, engine):
        trigger = _trigger(schedule_frequency=ScheduleFrequency.MONTHLY, schedule_time="08:00")
        now = datetime(2026, 3, 15, 10, 0, tzinfo=timezone.utc)
        result = engine.calculate_next_run(trigger, reference_time=now)
        assert result is not None
        assert result.month == 4
        assert result.day == 1
        assert result.hour == 8

    def test_next_run_hourly(self, engine):
        trigger = _trigger(schedule_frequency=ScheduleFrequency.HOURLY)
        now = datetime(2026, 3, 15, 10, 30, tzinfo=timezone.utc)
        last_run = datetime(2026, 3, 15, 9, 30, tzinfo=timezone.utc)
        result = engine.calculate_next_run(trigger, last_run=last_run, reference_time=now)
        assert result is not None
        assert result == last_run + timedelta(hours=1)

    def test_next_run_one_time(self, engine):
        trigger = _trigger(schedule_frequency=ScheduleFrequency.ONE_TIME)
        # First run — no last_run
        result = engine.calculate_next_run(trigger, last_run=None, reference_time=datetime.now(tz=timezone.utc))
        assert result is not None

    def test_next_run_one_time_already_ran(self, engine):
        trigger = _trigger(schedule_frequency=ScheduleFrequency.ONE_TIME)
        last_run = datetime(2026, 3, 15, tzinfo=timezone.utc)
        result = engine.calculate_next_run(trigger, last_run=last_run)
        assert result is None

    def test_next_run_one_time_with_start_date(self, engine):
        trigger = _trigger(
            schedule_frequency=ScheduleFrequency.ONE_TIME,
            start_date="2026-06-01T12:00:00",
        )
        result = engine.calculate_next_run(trigger, last_run=None)
        assert result is not None
        assert result.month == 6
        assert result.day == 1

    def test_next_run_custom_interval(self, engine):
        trigger = _trigger(
            schedule_frequency=ScheduleFrequency.CUSTOM_INTERVAL,
            schedule_interval_minutes=30,
        )
        last_run = datetime(2026, 3, 15, 10, 0, tzinfo=timezone.utc)
        result = engine.calculate_next_run(trigger, last_run=last_run)
        assert result is not None
        assert result == last_run + timedelta(minutes=30)

    def test_next_run_custom_interval_no_last_run(self, engine):
        trigger = _trigger(
            schedule_frequency=ScheduleFrequency.CUSTOM_INTERVAL,
            schedule_interval_minutes=15,
        )
        now = datetime(2026, 3, 15, 10, 0, tzinfo=timezone.utc)
        result = engine.calculate_next_run(trigger, last_run=None, reference_time=now)
        assert result == now

    def test_next_run_manual_returns_none(self, engine):
        trigger = TriggerConfig(type=TriggerType.MANUAL)
        result = engine.calculate_next_run(trigger)
        assert result is None

    def test_next_run_condition_returns_now(self, engine):
        trigger = TriggerConfig(type=TriggerType.CONDITION)
        now = datetime(2026, 3, 15, 10, 0, tzinfo=timezone.utc)
        result = engine.calculate_next_run(trigger, reference_time=now)
        assert result == now

    def test_next_run_event_returns_none(self, engine):
        trigger = TriggerConfig(type=TriggerType.EVENT)
        result = engine.calculate_next_run(trigger)
        assert result is None

    def test_is_within_allowed_hours(self, engine):
        trigger = _trigger(allowed_hours_start=8, allowed_hours_end=17)
        in_hours = datetime(2026, 3, 15, 12, 0, tzinfo=timezone.utc)
        out_hours = datetime(2026, 3, 15, 20, 0, tzinfo=timezone.utc)
        assert engine.is_within_allowed_hours(trigger, in_hours) is True
        assert engine.is_within_allowed_hours(trigger, out_hours) is False

    def test_is_within_allowed_hours_no_restriction(self, engine):
        trigger = _trigger()
        assert engine.is_within_allowed_hours(trigger) is True

    def test_is_within_allowed_hours_overnight_range(self, engine):
        trigger = _trigger(allowed_hours_start=22, allowed_hours_end=6)
        late_night = datetime(2026, 3, 15, 2, 0, tzinfo=timezone.utc)
        morning = datetime(2026, 3, 15, 10, 0, tzinfo=timezone.utc)
        assert engine.is_within_allowed_hours(trigger, late_night) is True
        assert engine.is_within_allowed_hours(trigger, morning) is False

    def test_has_reached_max_executions(self, engine):
        trigger = _trigger(max_executions=5)
        assert engine.has_reached_max_executions(trigger, 4) is False
        assert engine.has_reached_max_executions(trigger, 5) is True
        assert engine.has_reached_max_executions(trigger, 10) is True

    def test_has_reached_max_executions_no_limit(self, engine):
        trigger = _trigger()
        assert engine.has_reached_max_executions(trigger, 1000) is False

    def test_is_expired(self, engine):
        trigger = _trigger(end_date="2026-01-01T00:00:00")
        now = datetime(2026, 3, 15, tzinfo=timezone.utc)
        assert engine.is_expired(trigger, now) is True

    def test_is_not_expired(self, engine):
        trigger = _trigger(end_date="2027-01-01T00:00:00")
        now = datetime(2026, 3, 15, tzinfo=timezone.utc)
        assert engine.is_expired(trigger, now) is False

    def test_is_expired_no_end_date(self, engine):
        trigger = _trigger()
        assert engine.is_expired(trigger) is False

import asyncio
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import calendar

from backend.app.workflows.definition import TriggerConfig, TriggerType, ScheduleFrequency
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


class TriggerEngine:
    """Evaluates trigger conditions and determines when workflows should run."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()

    def calculate_next_run(self, trigger: TriggerConfig, last_run: Optional[datetime] = None, reference_time: Optional[datetime] = None) -> Optional[datetime]:
        """Calculate next execution time based on trigger configuration."""
        if trigger.type == TriggerType.MANUAL:
            return None  # Manual triggers don't have scheduled next_run
        
        if trigger.type == TriggerType.CONDITION:
            return reference_time or datetime.now(tz=timezone.utc)  # Check immediately
        
        if trigger.type == TriggerType.EVENT:
            return None  # Event triggers are checked on-demand

        if trigger.type == TriggerType.SCHEDULE:
            return self._calculate_schedule_next(trigger, last_run, reference_time)
        
        return None

    def _calculate_schedule_next(self, trigger: TriggerConfig, last_run: Optional[datetime], reference_time: Optional[datetime]) -> Optional[datetime]:
        """Calculate next run time for schedule triggers."""
        now = reference_time or datetime.now(tz=timezone.utc)
        
        if trigger.schedule_frequency == ScheduleFrequency.ONE_TIME:
            if last_run is not None:
                return None  # Already ran
            if trigger.start_date:
                start = datetime.fromisoformat(trigger.start_date)
                if start.tzinfo is None:
                    start = start.replace(tzinfo=timezone.utc)
                return start
            return now

        if trigger.schedule_frequency == ScheduleFrequency.CUSTOM_INTERVAL:
            if last_run:
                interval = timedelta(minutes=trigger.schedule_interval_minutes or 60)
                return last_run + interval
            return now

        if trigger.schedule_frequency == ScheduleFrequency.HOURLY:
            if last_run:
                return last_run + timedelta(hours=1)
            return now

        if trigger.schedule_frequency == ScheduleFrequency.DAILY:
            return self._next_daily(trigger, now)

        if trigger.schedule_frequency == ScheduleFrequency.WEEKLY:
            return self._next_weekly(trigger, now)

        if trigger.schedule_frequency == ScheduleFrequency.MONTHLY:
            return self._next_monthly(trigger, now)

        return None

    def _next_daily(self, trigger: TriggerConfig, now: datetime) -> datetime:
        time_str = trigger.schedule_time or "08:00"
        hour, minute = map(int, time_str.split(":"))
        next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if next_run <= now:
            next_run += timedelta(days=1)
        return next_run

    def _next_weekly(self, trigger: TriggerConfig, now: datetime) -> datetime:
        day_name = (trigger.schedule_day or "monday").lower()
        day_map = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}
        target_day = day_map.get(day_name, 0)
        time_str = trigger.schedule_time or "08:00"
        hour, minute = map(int, time_str.split(":"))
        
        days_ahead = target_day - now.weekday()
        if days_ahead < 0 or (days_ahead == 0 and now.replace(hour=hour, minute=minute) <= now):
            days_ahead += 7
        next_run = now + timedelta(days=days_ahead)
        return next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)

    def _next_monthly(self, trigger: TriggerConfig, now: datetime) -> datetime:
        time_str = trigger.schedule_time or "08:00"
        hour, minute = map(int, time_str.split(":"))
        day = 1  # Default to 1st of month
        
        try:
            next_run = now.replace(day=day, hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                # Next month
                if now.month == 12:
                    next_run = next_run.replace(year=now.year + 1, month=1)
                else:
                    next_run = next_run.replace(month=now.month + 1)
        except ValueError:
            # Handle months with fewer days (e.g., 31st in February)
            import calendar
            max_day = calendar.monthrange(now.year, now.month)[1]
            next_run = now.replace(day=min(day, max_day), hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                if now.month == 12:
                    next_run = next_run.replace(year=now.year + 1, month=1)
                else:
                    next_run = next_run.replace(month=now.month + 1)
        
        return next_run

    def is_within_allowed_hours(self, trigger: TriggerConfig, current_time: Optional[datetime] = None) -> bool:
        """Check if current time is within allowed execution hours."""
        if trigger.allowed_hours_start is None or trigger.allowed_hours_end is None:
            return True  # No restriction
        
        now = current_time or datetime.now(tz=timezone.utc)
        hour = now.hour
        
        if trigger.allowed_hours_start <= trigger.allowed_hours_end:
            return trigger.allowed_hours_start <= hour <= trigger.allowed_hours_end
        else:
            # Overnight range (e.g., 22-6)
            return hour >= trigger.allowed_hours_start or hour <= trigger.allowed_hours_end

    def has_reached_max_executions(self, trigger: TriggerConfig, execution_count: int) -> bool:
        """Check if workflow has reached maximum allowed executions."""
        if trigger.max_executions is None:
            return False
        return execution_count >= trigger.max_executions

    def is_expired(self, trigger: TriggerConfig, current_time: Optional[datetime] = None) -> bool:
        """Check if trigger has expired."""
        if trigger.end_date is None:
            return False
        now = current_time or datetime.now(tz=timezone.utc)
        end = datetime.fromisoformat(trigger.end_date)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        return now > end

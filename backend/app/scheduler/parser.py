"""Natural language schedule parser for AEVRIX Scheduler."""
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
from zoneinfo import ZoneInfo

from backend.app.core.logging import logger


DAYS_OF_WEEK = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}

FREQUENCY_KEYWORDS = {
    "daily": "daily", "every day": "daily", "everyday": "daily",
    "weekly": "weekly", "every week": "weekly",
    "monthly": "monthly", "every month": "monthly",
    "hourly": "hourly", "every hour": "hourly",
    "every morning": "daily", "every evening": "daily", "every night": "daily",
}


class ScheduleParser:
    """Parse natural language schedule descriptions into structured configs."""

    @staticmethod
    def parse_natural_language(text: str, user_tz: str = "UTC") -> Optional[Dict[str, Any]]:
        """Try to parse a natural language schedule from user text."""
        text_lower = text.lower().strip()

        # Check for interval patterns like "every 2 hours", "every 30 minutes"
        interval_match = re.search(r'every\s+(\d+)\s+(hours?|minutes?|mins?|mins|hr|hrs)', text_lower)
        if interval_match:
            num = int(interval_match.group(1))
            unit = interval_match.group(2)
            if 'hour' in unit or unit in ('hr', 'hrs'):
                return {"type": "interval", "interval_seconds": num * 3600, "frequency": "interval"}
            else:
                return {"type": "interval", "interval_seconds": num * 60, "frequency": "interval"}

        # Check for delay patterns like "in 30 minutes", "after 2 hours"
        delay_match = re.search(r'(?:in|after)\s+(\d+)\s+(hours?|minutes?|mins?|mins|days?|weeks?)', text_lower)
        if delay_match:
            num = int(delay_match.group(1))
            unit = delay_match.group(2)
            if 'day' in unit:
                delay_secs = num * 86400
            elif 'week' in unit:
                delay_secs = num * 604800
            elif 'hour' in unit:
                delay_secs = num * 3600
            else:
                delay_secs = num * 60
            return {"type": "delay", "delay_seconds": delay_secs, "frequency": "delay"}

        # Check for "every [day_of_week]"
        dow_match = re.search(r'every\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)', text_lower)
        if dow_match:
            day_name = dow_match.group(1)
            time_str = ScheduleParser._extract_time(text_lower)
            return {
                "type": "recurring",
                "frequency": "weekly",
                "day_of_week": day_name,
                "time": time_str or "09:00",
            }

        # Check for "every weekday"
        if 'every weekday' in text_lower:
            time_str = ScheduleParser._extract_time(text_lower)
            return {
                "type": "recurring",
                "frequency": "weekly",
                "day_of_week": "monday,tuesday,wednesday,thursday,friday",
                "time": time_str or "09:00",
            }

        # Check for "every day" / "daily" / "every morning" / "every evening"
        for keyword, freq in FREQUENCY_KEYWORDS.items():
            if keyword in text_lower:
                time_str = ScheduleParser._extract_time(text_lower)
                if not time_str:
                    if 'morning' in text_lower:
                        time_str = "08:00"
                    elif 'evening' in text_lower:
                        time_str = "18:00"
                    elif 'night' in text_lower:
                        time_str = "20:00"
                    else:
                        time_str = "09:00"
                return {"type": "recurring", "frequency": freq, "time": time_str}

        # Check for "every first day of the month"
        if 'first day of the month' in text_lower or '1st of the month' in text_lower:
            time_str = ScheduleParser._extract_time(text_lower)
            return {
                "type": "recurring",
                "frequency": "monthly",
                "day_of_month": 1,
                "time": time_str or "09:00",
            }

        # Check for "on the [N]th of every month"
        month_day_match = re.search(r'(?:on the |the )(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(?:every\s+)?month', text_lower)
        if month_day_match:
            day_num = int(month_day_match.group(1))
            time_str = ScheduleParser._extract_time(text_lower)
            return {
                "type": "recurring",
                "frequency": "monthly",
                "day_of_month": day_num,
                "time": time_str or "09:00",
            }

        # Check for "tomorrow at [time]"
        tomorrow_match = re.search(r'tomorrow\s+(?:at\s+)?(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)', text_lower)
        if tomorrow_match:
            time_str = ScheduleParser._normalize_time(tomorrow_match.group(1))
            return {"type": "one_time", "time": time_str, "date": "tomorrow"}

        # Check for "today at [time]"
        today_match = re.search(r'today\s+(?:at\s+)?(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)', text_lower)
        if today_match:
            time_str = ScheduleParser._normalize_time(today_match.group(1))
            return {"type": "one_time", "time": time_str, "date": "today"}

        # Check for time-only patterns like "at 8 PM", "at 8:30am"
        time_match = re.search(r'(?:at\s+)?(\d{1,2}(?::\d{2})?\s*(?:am|pm))', text_lower)
        if time_match:
            time_str = ScheduleParser._normalize_time(time_match.group(1))
            return {"type": "recurring", "frequency": "daily", "time": time_str}

        return None

    @staticmethod
    def _extract_time(text: str) -> Optional[str]:
        """Extract time string from text."""
        # Match patterns like "at 8 PM", "8:30am", "at 20:00"
        time_match = re.search(r'(\d{1,2}(?::\d{2})?\s*(?:am|pm))', text)
        if time_match:
            return ScheduleParser._normalize_time(time_match.group(1))

        # Match 24h format like "20:00", "08:30"
        time_24_match = re.search(r'(\d{1,2}:\d{2})', text)
        if time_24_match:
            return time_24_match.group(1)

        return None

    @staticmethod
    def _normalize_time(time_str: str) -> str:
        """Normalize time string to HH:MM 24h format."""
        time_str = time_str.strip().lower()

        # Handle AM/PM
        if 'pm' in time_str:
            time_str = time_str.replace('pm', '').strip()
            parts = time_str.split(':')
            hour = int(parts[0])
            if hour != 12:
                hour += 12
            minute = int(parts[1]) if len(parts) > 1 else 0
            return f"{hour:02d}:{minute:02d}"
        elif 'am' in time_str:
            time_str = time_str.replace('am', '').strip()
            parts = time_str.split(':')
            hour = int(parts[0])
            if hour == 12:
                hour = 0
            minute = int(parts[1]) if len(parts) > 1 else 0
            return f"{hour:02d}:{minute:02d}"

        # Already 24h format
        return time_str

    @staticmethod
    def compute_next_run(
        schedule_config: Dict[str, Any],
        timezone_str: str = "UTC",
        after: Optional[datetime] = None,
    ) -> Optional[datetime]:
        """Compute the next run time for a schedule configuration."""
        try:
            tz = ZoneInfo(timezone_str)
        except Exception:
            tz = timezone.utc

        now = after or datetime.now(tz=timezone.utc)
        local_now = now.astimezone(tz)

        sched_type = schedule_config.get("type", "one_time")
        time_str = schedule_config.get("time", "09:00")
        parts = time_str.split(":")
        target_hour = int(parts[0])
        target_minute = int(parts[1]) if len(parts) > 1 else 0

        if sched_type == "one_time":
            date_str = schedule_config.get("date")
            if date_str == "tomorrow":
                target_date = (local_now + timedelta(days=1)).date()
            elif date_str == "today":
                target_date = local_now.date()
            else:
                target_date = local_now.date() + timedelta(days=1)
            run_local = datetime(target_date.year, target_date.month, target_date.day,
                                 target_hour, target_minute, tzinfo=tz)
            if run_local <= local_now:
                run_local = run_local + timedelta(days=1)
            return run_local.astimezone(timezone.utc)

        if sched_type == "delay":
            delay_secs = schedule_config.get("delay_seconds", 3600)
            return now + timedelta(seconds=delay_secs)

        if sched_type == "interval":
            interval_secs = schedule_config.get("interval_seconds", 3600)
            return now + timedelta(seconds=interval_secs)

        if sched_type == "condition_watch":
            interval_secs = schedule_config.get("interval_seconds", 3600)
            return now + timedelta(seconds=interval_secs)

        if sched_type == "recurring":
            frequency = schedule_config.get("frequency", "daily")

            if frequency == "hourly":
                return now + timedelta(hours=1)

            if frequency == "daily":
                run_local = datetime(local_now.year, local_now.month, local_now.day,
                                     target_hour, target_minute, tzinfo=tz)
                if run_local <= local_now:
                    run_local = run_local + timedelta(days=1)
                return run_local.astimezone(timezone.utc)

            if frequency == "weekly":
                dow_str = schedule_config.get("day_of_week", "monday")
                days = [d.strip() for d in dow_str.split(",")]
                target_days = sorted([DAYS_OF_WEEK.get(d, 0) for d in days if d in DAYS_OF_WEEK])
                if not target_days:
                    target_days = [0]

                run_local = datetime(local_now.year, local_now.month, local_now.day,
                                     target_hour, target_minute, tzinfo=tz)

                for _ in range(8):
                    if run_local.weekday() in target_days and run_local > local_now:
                        return run_local.astimezone(timezone.utc)
                    run_local = run_local + timedelta(days=1)

                return run_local.astimezone(timezone.utc)

            if frequency == "monthly":
                day_of_month = schedule_config.get("day_of_month", 1)
                run_local = datetime(local_now.year, local_now.month, day_of_month,
                                     target_hour, target_minute, tzinfo=tz)
                if run_local <= local_now:
                    if local_now.month == 12:
                        run_local = datetime(local_now.year + 1, 1, day_of_month,
                                             target_hour, target_minute, tzinfo=tz)
                    else:
                        run_local = datetime(local_now.year, local_now.month + 1, day_of_month,
                                             target_hour, target_minute, tzinfo=tz)
                return run_local.astimezone(timezone.utc)

        return now + timedelta(hours=1)

    @staticmethod
    def validate_schedule(schedule_config: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate a schedule configuration."""
        sched_type = schedule_config.get("type", "one_time")
        valid_types = {"one_time", "recurring", "interval", "delay", "condition_watch"}
        if sched_type not in valid_types:
            return False, f"Invalid task type: {sched_type}"

        if sched_type == "recurring":
            freq = schedule_config.get("frequency")
            valid_freqs = {"daily", "weekly", "monthly", "hourly"}
            if freq not in valid_freqs:
                return False, f"Invalid frequency: {freq}"

        if sched_type == "interval":
            interval = schedule_config.get("interval_seconds", 0)
            if interval < 60:
                return False, "Minimum interval is 60 seconds"

        if sched_type == "delay":
            delay = schedule_config.get("delay_seconds", 0)
            if delay <= 0:
                return False, "Delay must be positive"

        time_str = schedule_config.get("time")
        if time_str:
            parts = time_str.split(":")
            try:
                h, m = int(parts[0]), int(parts[1]) if len(parts) > 1 else 0
                if not (0 <= h <= 23 and 0 <= m <= 59):
                    return False, f"Invalid time: {time_str}"
            except (ValueError, IndexError):
                return False, f"Invalid time format: {time_str}"

        return True, "OK"

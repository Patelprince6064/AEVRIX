import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone


class NotificationPreferences:
    def __init__(self):
        self._preferences: Dict[str, Dict[str, Any]] = {}  # user_id -> preferences

    def get_preferences(self, user_id: str) -> Dict[str, Any]:
        if user_id not in self._preferences:
            self._preferences[user_id] = {
                "enabled": True,
                "channels": ["in_app"],
                "quiet_hours_start": None,
                "quiet_hours_end": None,
                "workflow_completed": True,
                "workflow_failed": True,
                "workflow_cancelled": True,
                "approval_required": True,
                "condition_triggered": True,
                "rate_limit_per_hour": 10,
            }
        return self._preferences[user_id]

    def update_preferences(self, user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        prefs = self.get_preferences(user_id)
        prefs.update(updates)
        self._preferences[user_id] = prefs
        return prefs

    def is_notification_enabled(self, user_id: str, notification_type: str) -> bool:
        prefs = self.get_preferences(user_id)
        if not prefs.get("enabled", True):
            return False
        return prefs.get(notification_type, True)

    def is_quiet_hours(self, user_id: str) -> bool:
        prefs = self.get_preferences(user_id)
        start = prefs.get("quiet_hours_start")
        end = prefs.get("quiet_hours_end")
        if not start or not end:
            return False
        now = datetime.now(tz=timezone.utc)
        hour = now.hour
        if start <= end:
            return start <= hour <= end
        else:
            return hour >= start or hour <= end

    def is_channel_allowed(self, user_id: str, channel: str) -> bool:
        prefs = self.get_preferences(user_id)
        return channel in prefs.get("channels", ["in_app"])

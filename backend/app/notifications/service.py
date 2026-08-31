import asyncio
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

from backend.app.notifications.notification import Notification, NotificationType, NotificationChannel
from backend.app.notifications.preferences import NotificationPreferences
from backend.app.core.logging import logger


class NotificationService:
    def __init__(self):
        self._notifications: Dict[str, Notification] = {}  # notification_id -> notification
        self._user_notifications: Dict[str, List[str]] = {}  # user_id -> [notification_ids]
        self._preferences = NotificationPreferences()
        self._rate_counts: Dict[str, int] = {}  # "user_id_hour" -> count

    async def send_notification(self, user_id: str, notification_type: str, title: str, message: str,
                                 workflow_id: Optional[str] = None, execution_id: Optional[str] = None,
                                 metadata: Optional[Dict] = None) -> Optional[Notification]:
        if not self._preferences.is_notification_enabled(user_id, notification_type):
            return None
        if self._preferences.is_quiet_hours(user_id):
            return None

        hour_key = f"{user_id}_{datetime.now(tz=timezone.utc).hour}"
        count = self._rate_counts.get(hour_key, 0)
        if count >= self._preferences.get_preferences(user_id).get("rate_limit_per_hour", 10):
            return None
        self._rate_counts[hour_key] = count + 1

        channels = self._preferences.get_preferences(user_id).get("channels", ["in_app"])
        
        notification = None
        for channel in channels:
            if self._preferences.is_channel_allowed(user_id, channel):
                notif = Notification(
                    user_id=user_id, notification_type=notification_type,
                    title=title, message=message, channel=channel,
                    workflow_id=workflow_id, execution_id=execution_id, metadata=metadata,
                )
                self._notifications[notif.id] = notif
                if user_id not in self._user_notifications:
                    self._user_notifications[user_id] = []
                self._user_notifications[user_id].append(notif.id)
                notification = notif
                break  # Send on first available channel

        return notification

    def get_notifications(self, user_id: str, unread_only: bool = False, limit: int = 50) -> List[Dict[str, Any]]:
        notif_ids = self._user_notifications.get(user_id, [])
        notifications = []
        for nid in notif_ids:
            n = self._notifications.get(nid)
            if n and (not unread_only or not n.read):
                notifications.append(n.to_dict())
        notifications.sort(key=lambda x: x["sent_at"], reverse=True)
        return notifications[:limit]

    def mark_read(self, notification_id: str) -> bool:
        n = self._notifications.get(notification_id)
        if n:
            n.read = True
            return True
        return False

    def get_unread_count(self, user_id: str) -> int:
        notif_ids = self._user_notifications.get(user_id, [])
        return sum(1 for nid in notif_ids if self._notifications.get(nid) and not self._notifications[nid].read)

    def get_preferences(self, user_id: str) -> Dict[str, Any]:
        return self._preferences.get_preferences(user_id)

    def update_preferences(self, user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        return self._preferences.update_preferences(user_id, updates)

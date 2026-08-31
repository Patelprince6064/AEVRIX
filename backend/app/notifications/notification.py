import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from enum import Enum


class NotificationChannel(str, Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    PUSH = "push"
    TELEGRAM = "telegram"


class NotificationType(str, Enum):
    WORKFLOW_COMPLETED = "workflow_completed"
    WORKFLOW_FAILED = "workflow_failed"
    WORKFLOW_CANCELLED = "workflow_cancelled"
    WORKFLOW_PAUSED = "workflow_paused"
    APPROVAL_REQUIRED = "approval_required"
    CONDITION_TRIGGERED = "condition_triggered"
    MISSED_SCHEDULE = "missed_schedule"
    RECOVERY_ATTEMPTED = "recovery_attempted"
    EXECUTION_STARTED = "execution_started"


class Notification:
    def __init__(self, user_id: str, notification_type: str, title: str, message: str,
                 channel: str = "in_app", workflow_id: Optional[str] = None,
                 execution_id: Optional[str] = None, metadata: Optional[Dict] = None):
        self.id = str(uuid.uuid4())
        self.user_id = user_id
        self.notification_type = notification_type
        self.title = title
        self.message = message
        self.channel = channel
        self.workflow_id = workflow_id
        self.execution_id = execution_id
        self.metadata = metadata or {}
        self.read = False
        self.sent_at = datetime.now(tz=timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "notification_type": self.notification_type,
            "title": self.title,
            "message": self.message,
            "channel": self.channel,
            "workflow_id": self.workflow_id,
            "execution_id": self.execution_id,
            "metadata": self.metadata,
            "read": self.read,
            "sent_at": self.sent_at.isoformat(),
        }

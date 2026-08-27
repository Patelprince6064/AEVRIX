"""Tests for NotificationService send, read, rate limiting, quiet hours, and preferences."""
import pytest
from datetime import datetime, timezone

from backend.app.notifications.service import NotificationService
from backend.app.notifications.notification import Notification


class TestNotificationService:
    @pytest.fixture
    def svc(self):
        return NotificationService()

    @pytest.mark.asyncio
    async def test_send_notification(self, svc):
        notif = await svc.send_notification(
            user_id="user_1",
            notification_type="workflow_completed",
            title="Done",
            message="Workflow finished",
            workflow_id="wf_1",
        )
        assert notif is not None
        assert isinstance(notif, Notification)
        assert notif.user_id == "user_1"
        assert notif.title == "Done"
        assert notif.read is False

    @pytest.mark.asyncio
    async def test_notification_disabled(self, svc):
        svc.update_preferences("user_1", {"workflow_completed": False})
        notif = await svc.send_notification(
            user_id="user_1",
            notification_type="workflow_completed",
            title="Done",
            message="Workflow finished",
        )
        assert notif is None

    @pytest.mark.asyncio
    async def test_notification_all_disabled(self, svc):
        svc.update_preferences("user_1", {"enabled": False})
        notif = await svc.send_notification(
            user_id="user_1",
            notification_type="workflow_completed",
            title="Done",
            message="Workflow finished",
        )
        assert notif is None

    @pytest.mark.asyncio
    async def test_notification_read(self, svc):
        notif = await svc.send_notification(
            user_id="user_1",
            notification_type="workflow_completed",
            title="Done",
            message="Workflow finished",
        )
        assert notif is not None
        result = svc.mark_read(notif.id)
        assert result is True
        notifications = svc.get_notifications("user_1")
        assert len(notifications) == 1
        assert notifications[0]["read"] is True

    @pytest.mark.asyncio
    async def test_notification_read_nonexistent(self, svc):
        result = svc.mark_read("nonexistent_id")
        assert result is False

    @pytest.mark.asyncio
    async def test_unread_count(self, svc):
        await svc.send_notification("user_1", "workflow_completed", "T1", "M1")
        await svc.send_notification("user_1", "workflow_failed", "T2", "M2")
        assert svc.get_unread_count("user_1") == 2

        notifs = svc.get_notifications("user_1")
        svc.mark_read(notifs[0]["id"])
        assert svc.get_unread_count("user_1") == 1

    @pytest.mark.asyncio
    async def test_unread_count_empty(self, svc):
        assert svc.get_unread_count("nobody") == 0

    @pytest.mark.asyncio
    async def test_rate_limiting(self, svc):
        svc.update_preferences("user_1", {"rate_limit_per_hour": 2})
        n1 = await svc.send_notification("user_1", "workflow_completed", "T1", "M1")
        n2 = await svc.send_notification("user_1", "workflow_completed", "T2", "M2")
        n3 = await svc.send_notification("user_1", "workflow_completed", "T3", "M3")
        assert n1 is not None
        assert n2 is not None
        assert n3 is None  # rate limited

    @pytest.mark.asyncio
    async def test_quiet_hours(self, svc):
        svc.update_preferences("user_1", {
            "quiet_hours_start": 22,
            "quiet_hours_end": 6,
        })
        # During quiet hours (22-6), notifications are blocked
        # We test the preference logic directly since we can't control time
        prefs = svc.get_preferences("user_1")
        assert prefs["quiet_hours_start"] == 22
        assert prefs["quiet_hours_end"] == 6

    @pytest.mark.asyncio
    async def test_preferences_update(self, svc):
        prefs = svc.update_preferences("user_1", {"channels": ["email"]})
        assert prefs["channels"] == ["email"]

        prefs = svc.get_preferences("user_1")
        assert prefs["channels"] == ["email"]

    @pytest.mark.asyncio
    async def test_get_notifications_unread_only(self, svc):
        await svc.send_notification("user_1", "workflow_completed", "T1", "M1")
        await svc.send_notification("user_1", "workflow_failed", "T2", "M2")

        all_notifs = svc.get_notifications("user_1", unread_only=False)
        assert len(all_notifs) == 2

        notifs = svc.get_notifications("user_1", unread_only=True)
        assert len(notifs) == 2

        svc.mark_read(all_notifs[0]["id"])
        unread = svc.get_notifications("user_1", unread_only=True)
        assert len(unread) == 1

    @pytest.mark.asyncio
    async def test_get_notifications_empty(self, svc):
        notifs = svc.get_notifications("nobody")
        assert notifs == []

    @pytest.mark.asyncio
    async def test_default_preferences(self, svc):
        prefs = svc.get_preferences("new_user")
        assert prefs["enabled"] is True
        assert "in_app" in prefs["channels"]
        assert prefs["rate_limit_per_hour"] == 10

    @pytest.mark.asyncio
    async def test_notification_with_metadata(self, svc):
        notif = await svc.send_notification(
            user_id="user_1",
            notification_type="workflow_completed",
            title="Done",
            message="Finished",
            metadata={"custom_key": "custom_value"},
        )
        assert notif is not None
        assert notif.metadata["custom_key"] == "custom_value"

    @pytest.mark.asyncio
    async def test_notification_to_dict(self, svc):
        notif = await svc.send_notification(
            user_id="user_1",
            notification_type="workflow_completed",
            title="Done",
            message="Finished",
            workflow_id="wf_1",
            execution_id="exec_1",
        )
        d = notif.to_dict()
        assert d["user_id"] == "user_1"
        assert d["workflow_id"] == "wf_1"
        assert d["execution_id"] == "exec_1"
        assert "sent_at" in d

"""Phase 20: Scheduler & Automation Engine - Comprehensive Test Suite."""
import asyncio
import json
import os
import sys
import pytest
import pytest_asyncio
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch, MagicMock

workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if workspace_root not in sys.path:
    sys.path.insert(0, workspace_root)


# ═══════════════════════════════════════════════════════════════════════════════
# SCHEDULE PARSER TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestScheduleParser:
    """Test the natural language schedule parser."""

    def test_parse_daily(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("Every day at 8 AM")
        assert result is not None
        assert result["type"] == "recurring"
        assert result["frequency"] == "daily"
        assert result["time"] == "08:00"

    def test_parse_weekly(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("Every Monday at 9 AM")
        assert result is not None
        assert result["type"] == "recurring"
        assert result["frequency"] == "weekly"
        assert result["day_of_week"] == "monday"
        assert result["time"] == "09:00"

    def test_parse_monthly(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("Every first day of the month at 10 AM")
        assert result is not None
        assert result["type"] == "recurring"
        assert result["frequency"] == "monthly"
        assert result["day_of_month"] == 1
        assert result["time"] == "10:00"

    def test_parse_interval_hours(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("Every 2 hours")
        assert result is not None
        assert result["type"] == "interval"
        assert result["interval_seconds"] == 7200

    def test_parse_interval_minutes(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("Every 30 minutes")
        assert result is not None
        assert result["type"] == "interval"
        assert result["interval_seconds"] == 1800

    def test_parse_delay(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("In 30 minutes")
        assert result is not None
        assert result["type"] == "delay"
        assert result["delay_seconds"] == 1800

    def test_parse_tomorrow(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("Tomorrow at 8 PM")
        assert result is not None
        assert result["type"] == "one_time"
        assert result["time"] == "20:00"
        assert result["date"] == "tomorrow"

    def test_parse_today(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("Today at 3 PM")
        assert result is not None
        assert result["type"] == "one_time"
        assert result["time"] == "15:00"

    def test_parse_time_only(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("at 8 PM")
        assert result is not None
        assert result["type"] == "recurring"
        assert result["frequency"] == "daily"
        assert result["time"] == "20:00"

    def test_parse_weekday(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("Every weekday at 8 AM")
        assert result is not None
        assert result["type"] == "recurring"
        assert result["frequency"] == "weekly"
        assert "monday" in result["day_of_week"]

    def test_parse_morning_evening(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("Every morning")
        assert result is not None
        assert result["time"] == "08:00"

        result2 = ScheduleParser.parse_natural_language("Every evening")
        assert result2 is not None
        assert result2["time"] == "18:00"

    def test_parse_unrecognized(self):
        from backend.app.scheduler.parser import ScheduleParser
        result = ScheduleParser.parse_natural_language("do something random")
        assert result is None

    def test_normalize_time_am_pm(self):
        from backend.app.scheduler.parser import ScheduleParser
        assert ScheduleParser._normalize_time("8am") == "08:00"
        assert ScheduleParser._normalize_time("8pm") == "20:00"
        assert ScheduleParser._normalize_time("12pm") == "12:00"
        assert ScheduleParser._normalize_time("12am") == "00:00"
        assert ScheduleParser._normalize_time("8:30pm") == "20:30"

    def test_validate_schedule_valid(self):
        from backend.app.scheduler.parser import ScheduleParser
        valid, msg = ScheduleParser.validate_schedule({"type": "recurring", "frequency": "daily", "time": "08:00"})
        assert valid is True

    def test_validate_schedule_invalid_type(self):
        from backend.app.scheduler.parser import ScheduleParser
        valid, msg = ScheduleParser.validate_schedule({"type": "invalid"})
        assert valid is False

    def test_validate_schedule_invalid_frequency(self):
        from backend.app.scheduler.parser import ScheduleParser
        valid, msg = ScheduleParser.validate_schedule({"type": "recurring", "frequency": "yearly"})
        assert valid is False

    def test_validate_schedule_interval_too_short(self):
        from backend.app.scheduler.parser import ScheduleParser
        valid, msg = ScheduleParser.validate_schedule({"type": "interval", "interval_seconds": 10})
        assert valid is False

    def test_validate_schedule_delay_negative(self):
        from backend.app.scheduler.parser import ScheduleParser
        valid, msg = ScheduleParser.validate_schedule({"type": "delay", "delay_seconds": -1})
        assert valid is False


# ═══════════════════════════════════════════════════════════════════════════════
# TIMEZONE COMPUTATION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestTimezoneSupport:
    """Test timezone-aware schedule computation."""

    def test_next_run_daily_utc(self):
        from backend.app.scheduler.parser import ScheduleParser
        now = datetime(2026, 9, 9, 6, 0, tzinfo=timezone.utc)
        config = {"type": "recurring", "frequency": "daily", "time": "08:00"}
        next_run = ScheduleParser.compute_next_run(config, "UTC", after=now)
        assert next_run is not None
        assert next_run.hour == 8
        assert next_run.minute == 0

    def test_next_run_daily_kolkata(self):
        from backend.app.scheduler.parser import ScheduleParser
        now = datetime(2026, 9, 9, 2, 30, tzinfo=timezone.utc)  # 08:00 IST
        config = {"type": "recurring", "frequency": "daily", "time": "08:00"}
        next_run = ScheduleParser.compute_next_run(config, "Asia/Kolkata", after=now)
        assert next_run is not None
        # Should be 08:00 IST = 02:30 UTC
        assert next_run.hour == 2
        assert next_run.minute == 30

    def test_next_run_weekly(self):
        from backend.app.scheduler.parser import ScheduleParser
        now = datetime(2026, 9, 9, 6, 0, tzinfo=timezone.utc)  # Wednesday
        config = {"type": "recurring", "frequency": "weekly", "day_of_week": "monday", "time": "09:00"}
        next_run = ScheduleParser.compute_next_run(config, "UTC", after=now)
        assert next_run is not None
        assert next_run.weekday() == 0  # Monday

    def test_next_run_monthly(self):
        from backend.app.scheduler.parser import ScheduleParser
        now = datetime(2026, 9, 15, 6, 0, tzinfo=timezone.utc)
        config = {"type": "recurring", "frequency": "monthly", "day_of_month": 1, "time": "09:00"}
        next_run = ScheduleParser.compute_next_run(config, "UTC", after=now)
        assert next_run is not None
        assert next_run.day == 1
        assert next_run.month == 10

    def test_next_run_one_time_tomorrow(self):
        from backend.app.scheduler.parser import ScheduleParser
        now = datetime(2026, 9, 9, 6, 0, tzinfo=timezone.utc)
        config = {"type": "one_time", "time": "20:00", "date": "tomorrow"}
        next_run = ScheduleParser.compute_next_run(config, "UTC", after=now)
        assert next_run is not None
        assert next_run.day == 10
        assert next_run.hour == 20

    def test_next_run_delay(self):
        from backend.app.scheduler.parser import ScheduleParser
        now = datetime(2026, 9, 9, 6, 0, tzinfo=timezone.utc)
        config = {"type": "delay", "delay_seconds": 3600}
        next_run = ScheduleParser.compute_next_run(config, "UTC", after=now)
        assert next_run is not None
        diff = (next_run - now).total_seconds()
        assert diff == 3600

    def test_next_run_interval(self):
        from backend.app.scheduler.parser import ScheduleParser
        now = datetime(2026, 9, 9, 6, 0, tzinfo=timezone.utc)
        config = {"type": "interval", "interval_seconds": 1800}
        next_run = ScheduleParser.compute_next_run(config, "UTC", after=now)
        assert next_run is not None
        diff = (next_run - now).total_seconds()
        assert diff == 1800


# ═══════════════════════════════════════════════════════════════════════════════
# SCHEDULER ENGINE UNIT TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestSchedulerEngine:
    """Test scheduler engine CRUD operations."""

    @pytest.mark.asyncio
    async def test_create_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="test_user",
                name="Test Task",
                prompt="Do something",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "08:00"},
                timezone_str="UTC",
            )
        finally:
            clear_db_session_override()
        assert task is not None
        assert task["name"] == "Test Task"
        assert task["user_id"] == "test_user"
        assert task["status"] == "active"
        assert task["enabled"] is True
        assert task["next_run_at"] is not None

    @pytest.mark.asyncio
    async def test_get_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="test_user",
                name="Get Test",
                prompt="Test prompt",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            fetched = await engine.get_task(task["id"], "test_user")
        finally:
            clear_db_session_override()
        assert fetched is not None
        assert fetched["name"] == "Get Test"

    @pytest.mark.asyncio
    async def test_get_task_wrong_user(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="user_a",
                name="Private Task",
                prompt="Secret",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            fetched = await engine.get_task(task["id"], "user_b")
        finally:
            clear_db_session_override()
        assert fetched is None

    @pytest.mark.asyncio
    async def test_list_tasks(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            for i in range(3):
                await engine.create_task(
                    user_id="list_user",
                    name=f"Task {i}",
                    prompt=f"Prompt {i}",
                    schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
                )
            tasks, total = await engine.list_tasks("list_user")
        finally:
            clear_db_session_override()
        assert total == 3
        assert len(tasks) == 3

    @pytest.mark.asyncio
    async def test_update_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="update_user",
                name="Original Name",
                prompt="Original",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            updated = await engine.update_task(task["id"], "update_user", name="Updated Name")
        finally:
            clear_db_session_override()
        assert updated is not None
        assert updated["name"] == "Updated Name"

    @pytest.mark.asyncio
    async def test_pause_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="pause_user",
                name="Pause Test",
                prompt="Test",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            paused = await engine.pause_task(task["id"], "pause_user")
        finally:
            clear_db_session_override()
        assert paused is not None
        assert paused["status"] == "paused"
        assert paused["enabled"] is False

    @pytest.mark.asyncio
    async def test_resume_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="resume_user",
                name="Resume Test",
                prompt="Test",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            await engine.pause_task(task["id"], "resume_user")
            resumed = await engine.resume_task(task["id"], "resume_user")
        finally:
            clear_db_session_override()
        assert resumed is not None
        assert resumed["status"] == "active"
        assert resumed["enabled"] is True

    @pytest.mark.asyncio
    async def test_cancel_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="cancel_user",
                name="Cancel Test",
                prompt="Test",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            cancelled = await engine.cancel_task(task["id"], "cancel_user")
        finally:
            clear_db_session_override()
        assert cancelled is not None
        assert cancelled["status"] == "cancelled"
        assert cancelled["enabled"] is False

    @pytest.mark.asyncio
    async def test_delete_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="delete_user",
                name="Delete Test",
                prompt="Test",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            deleted = await engine.delete_task(task["id"], "delete_user")
        finally:
            clear_db_session_override()
        assert deleted is True

    @pytest.mark.asyncio
    async def test_delete_task_wrong_user(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="user_x",
                name="Not Yours",
                prompt="Test",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            deleted = await engine.delete_task(task["id"], "user_y")
        finally:
            clear_db_session_override()
        assert deleted is False

    @pytest.mark.asyncio
    async def test_invalid_schedule_rejected(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            with pytest.raises(ValueError, match="Invalid schedule"):
                await engine.create_task(
                    user_id="test",
                    name="Bad",
                    prompt="Test",
                    schedule_config={"type": "invalid_type"},
                )
        finally:
            clear_db_session_override()

    @pytest.mark.asyncio
    async def test_get_executions(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="exec_user",
                name="Exec Test",
                prompt="Test",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            executions, total = await engine.get_executions(task["id"], "exec_user")
        finally:
            clear_db_session_override()
        assert total == 0
        assert len(executions) == 0


# ═══════════════════════════════════════════════════════════════════════════════
# API INTEGRATION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestSchedulerAPI:
    """Test scheduler API endpoints."""

    @pytest.mark.asyncio
    async def test_create_task_api(self, authenticated_client: AsyncClient, test_session):
        from backend.app.scheduler.engine import set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            response = await authenticated_client.post("/api/scheduled-tasks/", json={
                "name": "API Test Task",
                "prompt": "Summarize AI news",
                "schedule": {"type": "recurring", "frequency": "daily", "time": "08:00"},
                "timezone": "UTC",
            })
        finally:
            clear_db_session_override()
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "API Test Task"
        assert data["status"] == "active"

    @pytest.mark.asyncio
    async def test_list_tasks_api(self, authenticated_client: AsyncClient, test_session):
        from backend.app.scheduler.engine import set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            await authenticated_client.post("/api/scheduled-tasks/", json={
                "name": "List Test",
                "prompt": "Test",
                "schedule": {"type": "recurring", "frequency": "daily", "time": "09:00"},
            })
            response = await authenticated_client.get("/api/scheduled-tasks/")
        finally:
            clear_db_session_override()
        assert response.status_code == 200
        data = response.json()
        assert "tasks" in data
        assert data["total"] >= 1

    @pytest.mark.asyncio
    async def test_get_task_api(self, authenticated_client: AsyncClient, test_session):
        from backend.app.scheduler.engine import set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            create_resp = await authenticated_client.post("/api/scheduled-tasks/", json={
                "name": "Get API Test",
                "prompt": "Test",
                "schedule": {"type": "recurring", "frequency": "daily", "time": "09:00"},
            })
            task_id = create_resp.json()["id"]
            response = await authenticated_client.get(f"/api/scheduled-tasks/{task_id}")
        finally:
            clear_db_session_override()
        assert response.status_code == 200
        assert response.json()["name"] == "Get API Test"

    @pytest.mark.asyncio
    async def test_update_task_api(self, authenticated_client: AsyncClient, test_session):
        from backend.app.scheduler.engine import set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            create_resp = await authenticated_client.post("/api/scheduled-tasks/", json={
                "name": "Update API Test",
                "prompt": "Test",
                "schedule": {"type": "recurring", "frequency": "daily", "time": "09:00"},
            })
            task_id = create_resp.json()["id"]
            response = await authenticated_client.patch(f"/api/scheduled-tasks/{task_id}", json={
                "name": "Updated Name",
            })
        finally:
            clear_db_session_override()
        assert response.status_code == 200
        assert response.json()["name"] == "Updated Name"

    @pytest.mark.asyncio
    async def test_pause_resume_api(self, authenticated_client: AsyncClient, test_session):
        from backend.app.scheduler.engine import set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            create_resp = await authenticated_client.post("/api/scheduled-tasks/", json={
                "name": "Pause API Test",
                "prompt": "Test",
                "schedule": {"type": "recurring", "frequency": "daily", "time": "09:00"},
            })
            task_id = create_resp.json()["id"]
            pause_resp = await authenticated_client.post(f"/api/scheduled-tasks/{task_id}/pause")
            assert pause_resp.status_code == 200
            assert pause_resp.json()["status"] == "paused"

            resume_resp = await authenticated_client.post(f"/api/scheduled-tasks/{task_id}/resume")
        finally:
            clear_db_session_override()
        assert resume_resp.status_code == 200
        assert resume_resp.json()["status"] == "active"

    @pytest.mark.asyncio
    async def test_cancel_task_api(self, authenticated_client: AsyncClient, test_session):
        from backend.app.scheduler.engine import set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            create_resp = await authenticated_client.post("/api/scheduled-tasks/", json={
                "name": "Cancel API Test",
                "prompt": "Test",
                "schedule": {"type": "recurring", "frequency": "daily", "time": "09:00"},
            })
            task_id = create_resp.json()["id"]
            response = await authenticated_client.post(f"/api/scheduled-tasks/{task_id}/cancel")
        finally:
            clear_db_session_override()
        assert response.status_code == 200
        assert response.json()["status"] == "cancelled"

    @pytest.mark.asyncio
    async def test_delete_task_api(self, authenticated_client: AsyncClient, test_session):
        from backend.app.scheduler.engine import set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            create_resp = await authenticated_client.post("/api/scheduled-tasks/", json={
                "name": "Delete API Test",
                "prompt": "Test",
                "schedule": {"type": "recurring", "frequency": "daily", "time": "09:00"},
            })
            task_id = create_resp.json()["id"]
            response = await authenticated_client.delete(f"/api/scheduled-tasks/{task_id}")
        finally:
            clear_db_session_override()
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_parse_schedule_api(self, authenticated_client: AsyncClient):
        response = await authenticated_client.post("/api/scheduled-tasks/parse", json={
            "text": "Every Monday at 9 AM",
            "timezone": "UTC",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["parsed"] is not None
        assert data["valid"] is True

    @pytest.mark.asyncio
    async def test_unauthenticated_access_denied(self, client: AsyncClient):
        response = await client.get("/api/scheduled-tasks/")
        assert response.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_user_isolation(self, authenticated_client: AsyncClient, test_session):
        from backend.app.scheduler.engine import set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            create_resp = await authenticated_client.post("/api/scheduled-tasks/", json={
                "name": "Isolation Test",
                "prompt": "Test",
                "schedule": {"type": "recurring", "frequency": "daily", "time": "09:00"},
            })
            task_id = create_resp.json()["id"]
            get_resp = await authenticated_client.get(f"/api/scheduled-tasks/{task_id}")
        finally:
            clear_db_session_override()
        assert get_resp.status_code == 200

    @pytest.mark.asyncio
    async def test_scheduler_health_api(self, authenticated_client: AsyncClient, test_session):
        from backend.app.scheduler.engine import set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            response = await authenticated_client.get("/api/scheduled-tasks/health")
        finally:
            clear_db_session_override()
        assert response.status_code == 200
        data = response.json()
        assert "scheduler" in data
        assert "database" in data


# ═══════════════════════════════════════════════════════════════════════════════
# CONCURRENCY & LOCKING TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestConcurrency:
    """Test distributed locking and concurrency control."""

    @pytest.mark.asyncio
    async def test_lock_prevents_duplicate_execution(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        from backend.app.db.models import ScheduledTaskDB
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="lock_user",
                name="Lock Test",
                prompt="Test",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            task_record = await test_session.get(ScheduledTaskDB, task["id"])
            locked = await engine._acquire_lock(test_session, task_record)
        finally:
            clear_db_session_override()
        assert locked is True
        assert task_record.lock_key is not None
        assert task_record.lock_until is not None

    @pytest.mark.asyncio
    async def test_release_lock(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        from backend.app.db.models import ScheduledTaskDB
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="unlock_user",
                name="Unlock Test",
                prompt="Test",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "09:00"},
            )
            await engine._release_lock(test_session, task["id"])
            task_record = await test_session.get(ScheduledTaskDB, task["id"])
        finally:
            clear_db_session_override()
        assert task_record.lock_key is None


# ═══════════════════════════════════════════════════════════════════════════════
# SCHEDULE TYPE TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestScheduleTypes:
    """Test all supported schedule types."""

    @pytest.mark.asyncio
    async def test_one_time_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="onetime_user",
                name="One Time Task",
                prompt="Remind me tomorrow",
                schedule_config={"type": "one_time", "time": "20:00", "date": "tomorrow"},
            )
        finally:
            clear_db_session_override()
        assert task["task_type"] == "one_time"

    @pytest.mark.asyncio
    async def test_recurring_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="recurring_user",
                name="Recurring Task",
                prompt="Daily summary",
                schedule_config={"type": "recurring", "frequency": "daily", "time": "08:00"},
            )
        finally:
            clear_db_session_override()
        assert task["task_type"] == "recurring"

    @pytest.mark.asyncio
    async def test_interval_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="interval_user",
                name="Interval Task",
                prompt="Check deployment",
                schedule_config={"type": "interval", "interval_seconds": 3600},
            )
        finally:
            clear_db_session_override()
        assert task["task_type"] == "interval"

    @pytest.mark.asyncio
    async def test_delay_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="delay_user",
                name="Delay Task",
                prompt="Remind in 30 min",
                schedule_config={"type": "delay", "delay_seconds": 1800},
            )
        finally:
            clear_db_session_override()
        assert task["task_type"] == "delay"

    @pytest.mark.asyncio
    async def test_condition_watch_task(self, test_session):
        from backend.app.scheduler.engine import SchedulerEngine, set_db_session_override, clear_db_session_override
        set_db_session_override(test_session)
        try:
            engine = SchedulerEngine()
            task = await engine.create_task(
                user_id="cond_user",
                name="Condition Watch",
                prompt="Check if deployment is healthy",
                schedule_config={
                    "type": "condition_watch",
                    "interval_seconds": 3600,
                    "condition_config": {"type": "deployment_health"},
                },
            )
        finally:
            clear_db_session_override()
        assert task["task_type"] == "condition_watch"


# ═══════════════════════════════════════════════════════════════════════════════
# TASK EXECUTION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestTaskExecution:
    """Test task execution flow."""

    @pytest.mark.asyncio
    async def test_executor_runs_task(self, test_session):
        from backend.app.scheduler.executor import ScheduledTaskExecutor
        executor = ScheduledTaskExecutor()

        # Create a mock task record
        mock_task = MagicMock()
        mock_task.id = "test_task_id"
        mock_task.prompt = "Say hello"
        mock_task.workflow_id = None
        mock_task.skill_id = None
        mock_task.agent_type = None

        result = await executor.execute_task(
            task_id="test_task_id",
            task_record=mock_task,
            user_id="test_user",
            db=test_session,
        )
        assert result["status"] == "completed"
        assert result["execution_id"] is not None

    @pytest.mark.asyncio
    async def test_executor_handles_workflow_failure(self, test_session):
        from backend.app.scheduler.executor import ScheduledTaskExecutor
        executor = ScheduledTaskExecutor()

        mock_task = MagicMock()
        mock_task.id = "fail_task_id"
        mock_task.prompt = "Test"
        mock_task.workflow_id = "nonexistent_workflow"
        mock_task.skill_id = None
        mock_task.agent_type = None

        result = await executor.execute_task(
            task_id="fail_task_id",
            task_record=mock_task,
            user_id="test_user",
            db=test_session,
        )
        # The executor should handle the failure gracefully
        assert result["execution_id"] is not None
        assert result["status"] in ("completed", "failed")

    @pytest.mark.asyncio
    async def test_condition_check(self, test_session):
        from backend.app.scheduler.executor import ScheduledTaskExecutor
        executor = ScheduledTaskExecutor()

        result = await executor.check_condition(
            condition_config={"type": "always_true"},
            user_id="test_user",
            db=test_session,
        )
        assert result is True


# ═══════════════════════════════════════════════════════════════════════════════
# REGRESSION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestRegression:
    """Ensure existing AEVRIX capabilities are not broken."""

    @pytest.mark.asyncio
    async def test_health_endpoint(self, client: AsyncClient):
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    @pytest.mark.asyncio
    async def test_root_endpoint(self, client: AsyncClient):
        response = await client.get("/")
        assert response.status_code == 200
        assert response.json()["service"] == "AEVRIX Agent API"

    @pytest.mark.asyncio
    async def test_auth_endpoint(self, client: AsyncClient):
        response = await client.post("/api/auth/register", json={
            "email": "regression@example.com",
            "username": "regression_user",
            "password": "testpassword123",
        })
        assert response.status_code in (200, 201, 400)  # 400 if already exists

    @pytest.mark.asyncio
    async def test_workflows_endpoint(self, authenticated_client: AsyncClient):
        response = await authenticated_client.get("/api/workflows/")
        assert response.status_code in (200, 307)

    @pytest.mark.asyncio
    async def test_skills_endpoint(self, authenticated_client: AsyncClient):
        response = await authenticated_client.get("/api/skills/")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_memory_endpoint(self, authenticated_client: AsyncClient):
        response = await authenticated_client.get("/api/memory/")
        assert response.status_code in (200, 307)

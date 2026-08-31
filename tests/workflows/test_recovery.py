"""Tests for RecoveryManager stale detection, recovery, failure classification, and retry delay."""
import pytest
import asyncio
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock

from backend.app.workflows.recovery import RecoveryManager


def _mock_settings():
    settings = MagicMock()
    settings.WORKFLOW_HEARTBEAT_TIMEOUT = 120.0
    settings.MAX_WORKFLOW_RETRIES = 3
    return settings


class TestRecoveryManager:
    @pytest.fixture
    def mgr(self):
        return RecoveryManager(settings=_mock_settings())

    @pytest.mark.asyncio
    async def test_detect_stale_executions(self, mgr):
        now = datetime.now(tz=timezone.utc)
        executions = [
            {
                "id": "exec_1",
                "status": "running",
                "last_heartbeat": (now - timedelta(seconds=200)).isoformat(),
            },
            {
                "id": "exec_2",
                "status": "running",
                "last_heartbeat": now.isoformat(),
            },
            {
                "id": "exec_3",
                "status": "completed",
                "last_heartbeat": (now - timedelta(seconds=500)).isoformat(),
            },
        ]
        stale = await mgr.detect_stale_executions(executions)
        assert len(stale) == 1
        assert stale[0]["id"] == "exec_1"
        assert "heartbeat_expired" in stale[0]["reason"]

    @pytest.mark.asyncio
    async def test_detect_stale_no_heartbeat(self, mgr):
        executions = [
            {"id": "exec_1", "status": "running", "last_heartbeat": None},
        ]
        stale = await mgr.detect_stale_executions(executions)
        assert len(stale) == 1
        assert stale[0]["reason"] == "no_heartbeat"

    @pytest.mark.asyncio
    async def test_detect_stale_non_running_skipped(self, mgr):
        executions = [
            {"id": "exec_1", "status": "completed", "last_heartbeat": None},
            {"id": "exec_2", "status": "failed", "last_heartbeat": None},
            {"id": "exec_3", "status": "queued", "last_heartbeat": None},
        ]
        stale = await mgr.detect_stale_executions(executions)
        assert len(stale) == 0

    @pytest.mark.asyncio
    async def test_detect_stale_heartbeat_recent(self, mgr):
        now = datetime.now(tz=timezone.utc)
        executions = [
            {
                "id": "exec_1",
                "status": "running",
                "last_heartbeat": (now - timedelta(seconds=10)).isoformat(),
            },
        ]
        stale = await mgr.detect_stale_executions(executions)
        assert len(stale) == 0

    @pytest.mark.asyncio
    async def test_detect_stale_empty(self, mgr):
        stale = await mgr.detect_stale_executions([])
        assert stale == []

    @pytest.mark.asyncio
    async def test_recover_from_checkpoint(self, mgr):
        execution = {"retry_count": 1}
        checkpoint = {"step_index": 2, "state": {"data": "val"}}
        result = await mgr.recover_execution(execution, checkpoint)
        assert result["action"] == "resume_from_checkpoint"
        assert result["step_index"] == 2
        assert result["retry_count"] == 2

    @pytest.mark.asyncio
    async def test_recover_without_checkpoint(self, mgr):
        execution = {"retry_count": 0}
        result = await mgr.recover_execution(execution, None)
        assert result["action"] == "restart"
        assert result["retry_count"] == 1

    @pytest.mark.asyncio
    async def test_recover_max_retries_exceeded(self, mgr):
        execution = {"retry_count": 3}
        result = await mgr.recover_execution(execution, None)
        assert result["action"] == "fail"
        assert "max_retries_exceeded" in result["reason"]

    @pytest.mark.asyncio
    async def test_classify_failure_timeout(self, mgr):
        result = await mgr.classify_failure("Operation timeout after 30s")
        assert result["category"] == "timeout"
        assert result["retryable"] is True
        assert "longer_timeout" in result["strategy"]

    @pytest.mark.asyncio
    async def test_classify_failure_network(self, mgr):
        result = await mgr.classify_failure("Network connection refused")
        assert result["category"] == "network"
        assert result["retryable"] is True
        assert "backoff" in result["strategy"]

    @pytest.mark.asyncio
    async def test_classify_failure_connection(self, mgr):
        result = await mgr.classify_failure("Connection reset by peer")
        assert result["category"] == "network"
        assert result["retryable"] is True

    @pytest.mark.asyncio
    async def test_classify_failure_permission(self, mgr):
        result = await mgr.classify_failure("Permission denied for resource")
        assert result["category"] == "permission"
        assert result["retryable"] is False
        assert "notify_user" in result["strategy"]

    @pytest.mark.asyncio
    async def test_classify_failure_unauthorized(self, mgr):
        result = await mgr.classify_failure("Unauthorized access attempt")
        assert result["category"] == "permission"
        assert result["retryable"] is False

    @pytest.mark.asyncio
    async def test_classify_failure_rate_limit(self, mgr):
        result = await mgr.classify_failure("Rate limit exceeded, try later")
        assert result["category"] == "rate_limit"
        assert result["retryable"] is True

    @pytest.mark.asyncio
    async def test_classify_failure_approval(self, mgr):
        result = await mgr.classify_failure("Requires approval from admin")
        assert result["category"] == "approval"
        assert result["retryable"] is False

    @pytest.mark.asyncio
    async def test_classify_failure_unknown(self, mgr):
        result = await mgr.classify_failure("Something weird happened")
        assert result["category"] == "unknown"
        assert result["retryable"] is True

    @pytest.mark.asyncio
    async def test_retry_delay_exponential_backoff(self, mgr):
        d0 = await mgr.calculate_retry_delay(0)
        d1 = await mgr.calculate_retry_delay(1)
        d2 = await mgr.calculate_retry_delay(2)
        d3 = await mgr.calculate_retry_delay(3)

        assert d0 == 10.0
        assert d1 == 20.0
        assert d2 == 40.0
        assert d3 == 80.0
        assert d1 > d0
        assert d2 > d1
        assert d3 > d2

    @pytest.mark.asyncio
    async def test_retry_delay_max_cap(self, mgr):
        d_large = await mgr.calculate_retry_delay(100)
        assert d_large <= 300.0

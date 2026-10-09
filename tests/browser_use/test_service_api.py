"""Integration tests: Browser Use task lifecycle through service + API (mocked Agent)."""
import asyncio

import pytest
import pytest_asyncio

from backend.app.browser_use.adapter import BrowserUseResult
from backend.app.browser_use.schemas import BrowserUseTaskRequest, BrowserUseTaskStatus


def _completed(task_id: str, summary: str = "Python 3.12 is current stable.") -> BrowserUseResult:
    return BrowserUseResult(
        task_id=task_id, status="completed", summary=summary,
        final_url="https://www.python.org/downloads/",
        sources=["https://www.python.org/", "https://www.python.org/downloads/"],
        duration_seconds=4.0)


def _approval(task_id: str) -> BrowserUseResult:
    return BrowserUseResult(
        task_id=task_id, status="completed", summary="Reached checkout.",
        final_url="https://shop.example.com/checkout",
        sources=["https://shop.example.com/checkout"],
        requires_approval=True, approval_reason="Detected consequential action 'submit_order'.",
        duration_seconds=6.0)


@pytest.fixture
def fresh_service(monkeypatch):
    """Isolated service singleton with a mocked browser-use runner."""
    from backend.app.browser_use import service as service_module
    service_module.BrowserUseTaskService._instance = None
    svc = service_module.get_browser_use_service()

    async def fake_run(**kwargs):
        await asyncio.sleep(0.05)
        return _completed(kwargs.get("task_id", "t"))

    monkeypatch.setattr(service_module, "run_browser_use_task", fake_run)
    yield svc
    service_module.BrowserUseTaskService._instance = None


def _req(task="Open the Python website and summarize the downloads page"):
    return BrowserUseTaskRequest(task=task)


class TestServiceLifecycle:
    @pytest.mark.asyncio
    async def test_submit_runs_to_completed(self, fresh_service):
        created = await fresh_service.submit("user-1", _req())
        assert created.status in (BrowserUseTaskStatus.QUEUED, BrowserUseTaskStatus.RUNNING)
        assert created.task_id
        for _ in range(100):
            current = fresh_service.get(created.task_id, "user-1")
            if current.status == BrowserUseTaskStatus.COMPLETED:
                break
            await asyncio.sleep(0.05)
        assert current.status == BrowserUseTaskStatus.COMPLETED
        assert "Python" in current.summary
        assert current.sources, "sources must be grounded in executed URLs"

    @pytest.mark.asyncio
    async def test_ownership_is_enforced(self, fresh_service):
        created = await fresh_service.submit("user-1", _req())
        assert fresh_service.get(created.task_id, "user-2") is None
        assert fresh_service.get("missing-id", "user-1") is None

    @pytest.mark.asyncio
    async def test_list_is_user_scoped(self, fresh_service):
        await fresh_service.submit("user-1", _req())
        await fresh_service.submit("user-2", _req())
        assert len(fresh_service.list("user-1")) == 1
        assert len(fresh_service.list("user-2")) == 1

    @pytest.mark.asyncio
    async def test_cancel_terminal_state(self, fresh_service):
        created = await fresh_service.submit("user-1", _req())
        cancelled = await fresh_service.cancel(created.task_id, "user-1")
        assert cancelled.status == BrowserUseTaskStatus.CANCELLED
        # Cancelling a terminal task is a no-op returning current state.
        again = await fresh_service.cancel(created.task_id, "user-1")
        assert again.status == BrowserUseTaskStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_cancel_other_users_task_is_none(self, fresh_service):
        created = await fresh_service.submit("user-1", _req())
        assert await fresh_service.cancel(created.task_id, "user-2") is None

    @pytest.mark.asyncio
    async def test_approval_flow(self, fresh_service, monkeypatch):
        from backend.app.browser_use import service as service_module

        async def fake_approval_run(**kwargs):
            await asyncio.sleep(0.05)
            return _approval(kwargs.get("task_id", "t"))

        monkeypatch.setattr(service_module, "run_browser_use_task", fake_approval_run)
        created = await fresh_service.submit("user-1", _req())
        for _ in range(100):
            current = fresh_service.get(created.task_id, "user-1")
            if current.status == BrowserUseTaskStatus.AWAITING_APPROVAL:
                break
            await asyncio.sleep(0.05)
        assert current.status == BrowserUseTaskStatus.AWAITING_APPROVAL
        assert current.requires_approval is True

        approved = await fresh_service.decide_approval(
            created.task_id, "user-1", "approve", "reviewed")
        assert approved.status == BrowserUseTaskStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_reject_cancels_task(self, fresh_service, monkeypatch):
        from backend.app.browser_use import service as service_module

        async def fake_approval_run(**kwargs):
            await asyncio.sleep(0.05)
            return _approval(kwargs.get("task_id", "t"))

        monkeypatch.setattr(service_module, "run_browser_use_task", fake_approval_run)
        created = await fresh_service.submit("user-1", _req())
        for _ in range(100):
            current = fresh_service.get(created.task_id, "user-1")
            if current.status == BrowserUseTaskStatus.AWAITING_APPROVAL:
                break
            await asyncio.sleep(0.05)
        rejected = await fresh_service.decide_approval(created.task_id, "user-1", "reject")
        assert rejected.status == BrowserUseTaskStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_concurrency_limit(self, fresh_service, monkeypatch):
        from backend.app.browser_use import service as service_module
        from backend.app.browser_use.service import BrowserUseBusy
        from backend.app.core.config import get_settings

        async def slow_run(**kwargs):
            await asyncio.sleep(2.0)
            return _completed(kwargs.get("task_id", "t"))

        monkeypatch.setattr(service_module, "run_browser_use_task", slow_run)
        monkeypatch.setattr(get_settings(), "BROWSER_USE_MAX_CONCURRENT_TASKS", 1)
        first = await fresh_service.submit("user-1", _req())
        assert first.status in (BrowserUseTaskStatus.QUEUED, BrowserUseTaskStatus.RUNNING)
        with pytest.raises(BrowserUseBusy):
            await fresh_service.submit("user-1", _req())
        await fresh_service.cancel(first.task_id, "user-1")


class TestApiRoutes:
    @pytest.mark.asyncio
    async def test_create_and_read_task(self, authenticated_client, monkeypatch):
        from backend.app.browser_use import service as service_module

        async def fake_run(**kwargs):
            await asyncio.sleep(0.05)
            return _completed(kwargs.get("task_id", "t"))

        monkeypatch.setattr(service_module, "run_browser_use_task", fake_run)
        resp = await authenticated_client.post(
            "/api/browser/use/tasks",
            json={"task": "Open the Python website and summarize the downloads page"})
        assert resp.status_code == 201, resp.text
        task_id = resp.json()["task_id"]
        assert task_id

        for _ in range(100):
            poll = await authenticated_client.get(f"/api/browser/use/tasks/{task_id}")
            assert poll.status_code == 200
            if poll.json()["status"] == "completed":
                break
            await asyncio.sleep(0.05)
        body = poll.json()
        assert body["summary"]
        assert body["sources"]

    @pytest.mark.asyncio
    async def test_invalid_task_rejected(self, authenticated_client):
        resp = await authenticated_client.post(
            "/api/browser/use/tasks", json={"task": "hi"})
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_blocked_transaction_rejected_safely(self, authenticated_client):
        resp = await authenticated_client.post(
            "/api/browser/use/tasks",
            json={"task": "Buy this laptop for me right now"})
        assert resp.status_code == 400
        assert "transaction" in resp.json()["error"]["message"].lower()

    @pytest.mark.asyncio
    async def test_blocked_transaction_rejected_fail_fast(self, fresh_service):
        from backend.app.browser_use.service import BrowserUseRejected
        with pytest.raises(BrowserUseRejected):
            await fresh_service.submit("user-1", BrowserUseTaskRequest(
                task="Buy this laptop for me right now"))

    @pytest.mark.asyncio
    async def test_cross_user_access_forbidden(self, authenticated_client, client, monkeypatch):
        from backend.app.browser_use import service as service_module

        async def fake_run(**kwargs):
            await asyncio.sleep(1.0)
            return _completed(kwargs.get("task_id", "t"))

        monkeypatch.setattr(service_module, "run_browser_use_task", fake_run)
        # Second user registered through the public API (proper session row).
        reg = await client.post(
            "/api/auth/register",
            json={"email": "other@example.com", "username": "other",
                  "password": "otherpassword123"})
        assert reg.status_code == 201, reg.text
        login = await client.post(
            "/api/auth/login",
            json={"email": "other@example.com", "password": "otherpassword123"})
        assert login.status_code == 200, login.text
        other_token = login.json()["token"]
        other_headers = {"Authorization": f"Bearer {other_token}"}

        resp = await authenticated_client.post(
            "/api/browser/use/tasks",
            json={"task": "Open the Python website and summarize the downloads page"})
        task_id = resp.json()["task_id"]
        other = await client.get(f"/api/browser/use/tasks/{task_id}", headers=other_headers)
        assert other.status_code == 404
        other_cancel = await client.post(
            f"/api/browser/use/tasks/{task_id}/cancel", headers=other_headers)
        assert other_cancel.status_code == 404
        await authenticated_client.post(f"/api/browser/use/tasks/{task_id}/cancel")

    @pytest.mark.asyncio
    async def test_missing_task_is_404(self, authenticated_client):
        resp = await authenticated_client.get("/api/browser/use/tasks/does-not-exist")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_cancel_endpoint(self, authenticated_client, monkeypatch):
        from backend.app.browser_use import service as service_module

        async def fake_run(**kwargs):
            await asyncio.sleep(1.0)
            return _completed(kwargs.get("task_id", "t"))

        monkeypatch.setattr(service_module, "run_browser_use_task", fake_run)
        resp = await authenticated_client.post(
            "/api/browser/use/tasks",
            json={"task": "Open the Python website and summarize the downloads page"})
        task_id = resp.json()["task_id"]
        cancelled = await authenticated_client.post(f"/api/browser/use/tasks/{task_id}/cancel")
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"

    @pytest.mark.asyncio
    async def test_tasks_alias_endpoints(self, authenticated_client, monkeypatch):
        from backend.app.browser_use import service as service_module

        async def fake_run(**kwargs):
            await asyncio.sleep(0.02)
            return _completed(kwargs.get("task_id", "t"))

        monkeypatch.setattr(service_module, "run_browser_use_task", fake_run)
        # Test POST /api/browser/tasks
        resp = await authenticated_client.post(
            "/api/browser/tasks",
            json={"task": "Open the Python website and summarize the downloads page"})
        assert resp.status_code == 201
        task_id = resp.json()["task_id"]

        # Test GET /api/browser/tasks
        list_resp = await authenticated_client.get("/api/browser/tasks")
        assert list_resp.status_code == 200
        assert any(t["task_id"] == task_id for t in list_resp.json())

        # Test GET /api/browser/tasks/{task_id}
        get_resp = await authenticated_client.get(f"/api/browser/tasks/{task_id}")
        assert get_resp.status_code == 200
        assert get_resp.json()["task_id"] == task_id


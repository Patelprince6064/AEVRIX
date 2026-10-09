"""Integration tests for WebResearchTaskService and REST API routes."""
import asyncio
import pytest
from httpx import AsyncClient

from backend.app.crawl4ai.schemas import (
    CrawlMode,
    ResearchPageResult,
    ResearchTaskRequest,
    ResearchTaskStatus,
)


def _fake_pages():
    return [
        ResearchPageResult(
            url="https://fastapi.tiangolo.com/tutorial/",
            canonical_url="https://fastapi.tiangolo.com/tutorial/",
            title="FastAPI Tutorial",
            markdown="# Tutorial\n\nFastAPI is a modern, fast web framework for building APIs with Python.",
            content_hash="h1",
            success=True,
            depth=0,
        ),
        ResearchPageResult(
            url="https://fastapi.tiangolo.com/dependencies/",
            canonical_url="https://fastapi.tiangolo.com/dependencies/",
            title="Dependencies",
            markdown="# Dependencies\n\nFastAPI has a very powerful and intuitive Dependency Injection system.",
            content_hash="h2",
            success=True,
            depth=1,
        ),
    ]


@pytest.fixture
def fresh_research_service(monkeypatch):
    from backend.app.crawl4ai import service as service_module

    service_module.WebResearchTaskService._instance = None
    svc = service_module.get_web_research_service()

    async def fake_crawl_bounded(*args, **kwargs):
        await asyncio.sleep(0.05)
        return _fake_pages()

    monkeypatch.setattr(svc._get_adapter(), "crawl_bounded", fake_crawl_bounded)
    yield svc
    service_module.WebResearchTaskService._instance = None


class TestResearchServiceLifecycle:
    @pytest.mark.asyncio
    async def test_submit_runs_to_completion(self, fresh_research_service):
        req = ResearchTaskRequest(
            query="FastAPI dependencies guide",
            start_urls=["https://fastapi.tiangolo.com/"],
        )
        created = await fresh_research_service.submit("user-1", req)
        assert created.task_id
        assert created.status in (ResearchTaskStatus.QUEUED, ResearchTaskStatus.RUNNING)

        for _ in range(50):
            current = fresh_research_service.get(created.task_id, "user-1")
            if current and current.status == ResearchTaskStatus.COMPLETED:
                break
            await asyncio.sleep(0.05)

        assert current.status == ResearchTaskStatus.COMPLETED
        assert current.pages_count == 2
        assert "FastAPI" in current.summary
        assert len(current.evidence) > 0

    @pytest.mark.asyncio
    async def test_cancellation(self, fresh_research_service, monkeypatch):
        async def slow_crawl(*args, **kwargs):
            await asyncio.sleep(2.0)
            return _fake_pages()

        monkeypatch.setattr(fresh_research_service._get_adapter(), "crawl_bounded", slow_crawl)

        req = ResearchTaskRequest(
            query="Slow crawl query",
            start_urls=["https://example.com"],
        )
        created = await fresh_research_service.submit("user-1", req)
        cancelled = await fresh_research_service.cancel(created.task_id, "user-1")
        assert cancelled.status == ResearchTaskStatus.CANCELLED


class TestResearchApiRoutes:
    @pytest.mark.asyncio
    async def test_create_and_read_research_task(self, authenticated_client: AsyncClient, monkeypatch):
        from backend.app.crawl4ai import service as service_module
        svc = service_module.get_web_research_service()

        async def fake_crawl(*args, **kwargs):
            await asyncio.sleep(0.05)
            return _fake_pages()

        monkeypatch.setattr(svc._get_adapter(), "crawl_bounded", fake_crawl)

        resp = await authenticated_client.post(
            "/api/research/tasks",
            json={
                "query": "FastAPI dependency injection patterns",
                "start_urls": ["https://fastapi.tiangolo.com/"],
                "max_pages": 3,
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        task_id = data["task_id"]

        # Poll until completed
        for _ in range(50):
            poll = await authenticated_client.get(f"/api/research/tasks/{task_id}")
            assert poll.status_code == 200
            if poll.json()["status"] == "completed":
                break
            await asyncio.sleep(0.05)

        body = poll.json()
        assert body["status"] == "completed"
        assert body["pages_count"] == 2
        assert len(body["evidence"]) > 0

        # Read pages endpoint
        pages_resp = await authenticated_client.get(f"/api/research/tasks/{task_id}/pages")
        assert pages_resp.status_code == 200
        assert len(pages_resp.json()) == 2

        # List tasks
        list_resp = await authenticated_client.get("/api/research/tasks")
        assert list_resp.status_code == 200
        assert any(t["task_id"] == task_id for t in list_resp.json())

    @pytest.mark.asyncio
    async def test_cross_user_isolation(self, authenticated_client: AsyncClient, client: AsyncClient, monkeypatch):
        from backend.app.crawl4ai import service as service_module
        svc = service_module.get_web_research_service()

        async def fake_crawl(*args, **kwargs):
            await asyncio.sleep(0.5)
            return _fake_pages()

        monkeypatch.setattr(svc._get_adapter(), "crawl_bounded", fake_crawl)

        # Create user 1 task
        resp = await authenticated_client.post(
            "/api/research/tasks",
            json={
                "query": "User 1 private research",
                "start_urls": ["https://example.com"],
            },
        )
        task_id = resp.json()["task_id"]

        # Register and login user 2
        reg = await client.post(
            "/api/auth/register",
            json={"email": "other_researcher@example.com", "username": "other_researcher", "password": "password123"},
        )
        assert reg.status_code == 201
        login = await client.post(
            "/api/auth/login",
            json={"email": "other_researcher@example.com", "password": "password123"},
        )
        token = login.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # User 2 tries to access User 1 task -> 404
        other_get = await client.get(f"/api/research/tasks/{task_id}", headers=headers)
        assert other_get.status_code == 404

        other_pages = await client.get(f"/api/research/tasks/{task_id}/pages", headers=headers)
        assert other_pages.status_code == 404

        other_cancel = await client.post(f"/api/research/tasks/{task_id}/cancel", headers=headers)
        assert other_cancel.status_code == 404

    @pytest.mark.asyncio
    async def test_nonexistent_task_is_404(self, authenticated_client: AsyncClient):
        resp = await authenticated_client.get("/api/research/tasks/does-not-exist")
        assert resp.status_code == 404

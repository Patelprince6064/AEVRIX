"""Unit tests: browser_use_task tool registration and validation."""
import pytest

from agent.tools.context import ToolContext


class TestBrowserUseTaskTool:
    def test_registered_in_default_registry(self):
        from agent.tools.builtin import create_default_tool_registry
        registry = create_default_tool_registry()
        assert registry.exists("browser_use_task")
        tool = registry.get("browser_use_task")
        schema = tool.get_schema()
        params = {p.name for p in schema.parameters}
        assert {"task", "start_url", "max_steps",
                "require_approval_for_sensitive_actions"} <= params

    def test_schema_serializes_for_llm(self):
        from agent.tools.builtin import create_default_tool_registry
        tool = create_default_tool_registry().get("browser_use_task")
        as_dict = tool.get_schema().to_dict()
        assert as_dict["name"] == "browser_use_task"

    @pytest.mark.asyncio
    async def test_rejects_empty_task(self):
        from agent.tools.web.browser_use_task import BrowserUseTaskTool
        result = await BrowserUseTaskTool().execute({"task": "  "}, ToolContext())
        assert not result.success

    @pytest.mark.asyncio
    async def test_rejects_non_http_start_url(self):
        from agent.tools.web.browser_use_task import BrowserUseTaskTool
        result = await BrowserUseTaskTool().execute(
            {"task": "Summarize this page", "start_url": "file:///etc/passwd"},
            ToolContext())
        assert not result.success
        assert result.error.code == "INVALID_URL"

    @pytest.mark.asyncio
    async def test_executes_through_service(self, monkeypatch):
        from agent.tools.web import browser_use_task as tool_module
        from backend.app.browser_use.schemas import (
            BrowserUseTaskResponse, BrowserUseTaskStatus)

        async def fake_submit(user_id, request):
            assert request.task.startswith("Summarize")
            assert request.max_steps == 5
            return BrowserUseTaskResponse(
                task_id="tool-task-1", status=BrowserUseTaskStatus.COMPLETED,
                summary="Done.", final_url="https://example.com/",
                sources=["https://example.com/"])

        class FakeService:
            async def submit(self, user_id, request):
                return await fake_submit(user_id, request)

            def get(self, task_id, user_id):
                return None

        monkeypatch.setattr(
            "backend.app.browser_use.service.get_browser_use_service",
            lambda: FakeService())
        from agent.tools.web.browser_use_task import BrowserUseTaskTool
        result = await BrowserUseTaskTool().execute(
            {"task": "Summarize example.com", "max_steps": 5}, ToolContext(user_id="u1"))
        assert result.success
        assert result.output["status"] == "completed"
        assert result.output["sources"] == ["https://example.com/"]

    @pytest.mark.asyncio
    async def test_failed_task_maps_to_tool_failure(self, monkeypatch):
        from agent.tools.web import browser_use_task as tool_module
        from backend.app.browser_use.schemas import (
            BrowserUseTaskResponse, BrowserUseTaskStatus)

        class FakeService:
            async def submit(self, user_id, request):
                return BrowserUseTaskResponse(
                    task_id="tool-task-2", status=BrowserUseTaskStatus.FAILED,
                    error="Task requests a consequential transaction.")

            def get(self, task_id, user_id):
                return None

        monkeypatch.setattr(
            "backend.app.browser_use.service.get_browser_use_service",
            lambda: FakeService())
        from agent.tools.web.browser_use_task import BrowserUseTaskTool
        result = await BrowserUseTaskTool().execute(
            {"task": "Buy this laptop for me"}, ToolContext())
        assert not result.success

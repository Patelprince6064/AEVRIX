"""Unit tests for ToolRegistry, ToolExecutor, ToolPermissionManager, and ToolResult."""
import pytest
from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.executor import ToolExecutor
from agent.tools.permissions import PermissionLevel, ToolPermissionError, ToolPermissionManager
from agent.tools.registry import DuplicateToolError, ToolNotFoundError, ToolRegistry
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema
from agent.tools.builtin import create_default_tool_registry


# ──────────────────────────────────────────────
# Fake Tools for Testing
# ──────────────────────────────────────────────

class EchoTool(BaseTool):
    name = "echo"
    description = "Echoes text back."
    permission_level = PermissionLevel.SAFE

    def get_schema(self):
        return ToolSchema(
            name="echo",
            description="Echo text",
            parameters=[ParameterProperty(name="text", type="string", description="Text to echo")]
        )

    async def execute(self, arguments, context):
        return ToolResult.ok(tool_name="echo", output=arguments.get("text", ""))


class BrokenTool(BaseTool):
    name = "broken"
    description = "Always raises."
    permission_level = PermissionLevel.SAFE

    def get_schema(self):
        return ToolSchema(name="broken", description="Broken tool", parameters=[])

    async def execute(self, arguments, context):
        raise RuntimeError("Intentional failure")


class DangerousTool(BaseTool):
    name = "dangerous"
    description = "Requires DANGEROUS permission."
    permission_level = PermissionLevel.DANGEROUS

    def get_schema(self):
        return ToolSchema(name="dangerous", description="Dangerous", parameters=[])

    async def execute(self, arguments, context):
        return ToolResult.ok(tool_name="dangerous", output="executed")


# ──────────────────────────────────────────────
# ToolRegistry Tests
# ──────────────────────────────────────────────

class TestToolRegistry:
    def setup_method(self):
        self.registry = ToolRegistry()

    def test_register_and_get(self):
        self.registry.register(EchoTool())
        tool = self.registry.get("echo")
        assert tool.name == "echo"

    def test_duplicate_registration_raises(self):
        self.registry.register(EchoTool())
        with pytest.raises(DuplicateToolError):
            self.registry.register(EchoTool())

    def test_get_nonexistent_raises(self):
        with pytest.raises(ToolNotFoundError):
            self.registry.get("nonexistent")

    def test_exists(self):
        self.registry.register(EchoTool())
        assert self.registry.exists("echo") is True
        assert self.registry.exists("other") is False

    def test_unregister(self):
        self.registry.register(EchoTool())
        self.registry.unregister("echo")
        assert self.registry.exists("echo") is False

    def test_list(self):
        self.registry.register(EchoTool())
        self.registry.register(BrokenTool())
        tools = self.registry.list()
        assert len(tools) == 2

    def test_get_schemas(self):
        self.registry.register(EchoTool())
        schemas = self.registry.get_schemas()
        assert len(schemas) == 1
        assert schemas[0].name == "echo"

    def test_get_openai_tools(self):
        self.registry.register(EchoTool())
        openai_tools = self.registry.get_openai_tools()
        assert openai_tools[0]["type"] == "function"
        assert openai_tools[0]["function"]["name"] == "echo"


# ──────────────────────────────────────────────
# ToolExecutor Tests
# ──────────────────────────────────────────────

class TestToolExecutor:
    def setup_method(self):
        self.registry = ToolRegistry()
        self.registry.register(EchoTool())
        self.registry.register(BrokenTool())
        self.executor = ToolExecutor(self.registry)

    @pytest.mark.asyncio
    async def test_successful_execution(self):
        ctx = ToolContext(permissions=["SAFE"])
        result = await self.executor.execute("echo", {"text": "hello"}, ctx)
        assert result.success is True
        assert result.output == "hello"

    @pytest.mark.asyncio
    async def test_tool_not_found(self):
        result = await self.executor.execute("nonexistent", {}, ToolContext())
        assert result.success is False
        assert result.error.code == "TOOL_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_broken_tool_contained(self):
        result = await self.executor.execute("broken", {}, ToolContext())
        assert result.success is False
        assert result.error.code == "EXECUTION_ERROR"

    @pytest.mark.asyncio
    async def test_json_string_arguments(self):
        result = await self.executor.execute("echo", '{"text": "json string"}', ToolContext())
        assert result.success is True
        assert result.output == "json string"

    @pytest.mark.asyncio
    async def test_duration_recorded(self):
        result = await self.executor.execute("echo", {"text": "hi"}, ToolContext())
        assert result.success is True
        assert result.duration_ms >= 0.0


# ──────────────────────────────────────────────
# ToolPermissionManager Tests
# ──────────────────────────────────────────────

class TestToolPermissionManager:
    def setup_method(self):
        self.manager = ToolPermissionManager(
            allowed_levels=[PermissionLevel.SAFE, PermissionLevel.RESTRICTED]
        )

    def test_safe_tool_allowed(self):
        result = self.manager.check_permission("echo", PermissionLevel.SAFE, ["SAFE"])
        assert result is True

    def test_dangerous_tool_globally_blocked(self):
        with pytest.raises(ToolPermissionError) as exc_info:
            self.manager.check_permission("dangerous", PermissionLevel.DANGEROUS, ["DANGEROUS"])
        assert exc_info.value.required_level == "DANGEROUS"

    def test_restricted_denied_by_context(self):
        with pytest.raises(ToolPermissionError):
            self.manager.check_permission("restricted_tool", PermissionLevel.RESTRICTED, ["SAFE"])


# ──────────────────────────────────────────────
# ToolResult Tests
# ──────────────────────────────────────────────

class TestToolResult:
    def test_ok_result(self):
        r = ToolResult.ok("calculator", 42, duration_ms=10.5)
        assert r.success is True
        assert r.tool_name == "calculator"
        assert r.output == 42
        assert r.duration_ms == 10.5

    def test_fail_result(self):
        r = ToolResult.fail("calculator", "DIVISION_BY_ZERO", "Cannot divide by zero")
        assert r.success is False
        assert r.error.code == "DIVISION_BY_ZERO"

    def test_to_llm_string_success(self):
        r = ToolResult.ok("calculator", 100)
        assert "100" in r.to_llm_string()

    def test_to_llm_string_failure(self):
        r = ToolResult.fail("calculator", "ERR", "Something went wrong")
        assert "Something went wrong" in r.to_llm_string()

    def test_to_llm_string_dict_output(self):
        r = ToolResult.ok("current_time", {"time": "10:30 AM", "tz": "UTC"})
        llm_str = r.to_llm_string()
        assert "10:30 AM" in llm_str


# ──────────────────────────────────────────────
# Default Registry Tests
# ──────────────────────────────────────────────

class TestDefaultRegistry:
    def test_default_registry_has_registered_tools(self):
        registry = create_default_tool_registry()
        tools = registry.list()
        names = {t.name for t in tools}
        expected_names = {
            "calculator",
            "current_time",
            "text_stats",
            "web_search",
            "open_url",
            "extract_page",
            "browser_open",
            "browser_read",
            "browser_scroll",
            "browser_back",
            "browser_click",
            "browser_use_task",
            "web_research",
            "file_list",
            "file_info",
            "file_read",
            "file_search",
            "file_delete",
            "python_execute",
            "python_analyze",
            "memory_search",
            "memory_create",
            "memory_update",
            "memory_delete",
            "memory_list",
            "document_search",
            "generate_document",
        }
        assert names == expected_names

    def test_all_tools_have_schemas(self):
        registry = create_default_tool_registry()
        schemas = registry.get_schemas()
        assert len(schemas) == 27
        for schema in schemas:
            assert schema.name
            assert schema.description


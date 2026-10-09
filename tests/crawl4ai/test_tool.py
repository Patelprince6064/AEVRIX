"""Unit tests for the WebResearchTool agent tool."""
import pytest
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.web.web_research import WebResearchTool
from backend.app.crawl4ai.schemas import (
    CrawlMode,
    ResearchEvidence,
    ResearchPageResult,
    ResearchTaskResponse,
    ResearchTaskStatus,
)


@pytest.fixture
def tool():
    return WebResearchTool()


@pytest.fixture
def context():
    return ToolContext(user_id="test_user_id")


def test_tool_metadata(tool):
    assert tool.name == "web_research"
    assert tool.permission_level == PermissionLevel.RESTRICTED
    assert tool.category == "web"


def test_tool_schema(tool):
    schema = tool.get_schema()
    assert schema.name == "web_research"
    param_names = [p.name for p in schema.parameters]
    assert "query" in param_names
    assert "start_urls" in param_names
    assert "max_pages" in param_names
    assert "max_depth" in param_names
    assert "mode" in param_names
    assert "ingest_into_rag" in param_names


@pytest.mark.asyncio
async def test_tool_execution_validation_errors(tool, context):
    # Empty query
    res = await tool.execute({"query": "", "start_urls": ["https://example.com"]}, context)
    assert res.success is False
    assert res.error.code == "INVALID_QUERY"

    # Missing URLs
    res = await tool.execute({"query": "Valid topic", "start_urls": []}, context)
    assert res.success is False
    assert res.error.code == "INVALID_URLS"

    # Non-http URLs
    res = await tool.execute({"query": "Valid topic", "start_urls": ["ftp://example.com"]}, context)
    assert res.success is False
    assert res.error.code == "INVALID_URLS"


@pytest.mark.asyncio
async def test_tool_execution_success(tool, context, monkeypatch):
    from backend.app.crawl4ai import service as service_module

    svc = service_module.get_web_research_service()

    fixed_resp = ResearchTaskResponse(
        task_id="test-task-123",
        status=ResearchTaskStatus.COMPLETED,
        query="Python features and architecture",
        summary="Found useful documentation on Python.",
        evidence=[
            ResearchEvidence(
                claim="Python is an interpreted language.",
                source_url="https://python.org",
                page_title="Python Home",
                evidence_excerpt="Python is an interpreted, high-level, general-purpose programming language.",
            )
        ],
        pages=[
            ResearchPageResult(
                url="https://python.org",
                title="Python Home",
                markdown="# Python",
                success=True,
            )
        ],
        pages_count=1,
        ingested=False,
    )

    async def fake_submit(user_id, request):
        return fixed_resp

    monkeypatch.setattr(svc, "submit", fake_submit)
    monkeypatch.setattr(svc, "get", lambda tid, uid: fixed_resp)


    result = await tool.execute(
        {
            "query": "Python features and architecture",
            "start_urls": ["https://python.org"],
            "max_pages": 1,
        },
        context,
    )

    assert result.success is True
    data = result.output
    assert data["task_id"] == "test-task-123"
    assert data["status"] == "completed"
    assert "Python" in data["summary"]
    assert len(data["evidence"]) == 1
    assert "https://python.org" in data["sources"]

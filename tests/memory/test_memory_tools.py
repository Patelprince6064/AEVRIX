"""Tests for MemorySearchTool, MemoryCreateTool, MemoryUpdateTool, MemoryDeleteTool, MemoryListTool."""
import pytest
from agent.memory.manager import MemoryConfig, MemoryManager
from agent.memory.mock_store import (
    MockEmbeddingProvider,
    MockMemoryStore,
    MockVectorStore,
)
from agent.tools.context import ToolContext
from agent.tools.memory import (
    MemoryCreateTool,
    MemoryDeleteTool,
    MemoryListTool,
    MemorySearchTool,
    MemoryUpdateTool,
)


@pytest.fixture
def memory_tool_context():
    store = MockMemoryStore()
    vector_store = MockVectorStore()
    embedder = MockEmbeddingProvider(dimensions=64)
    manager = MemoryManager(
        store=store,
        vector_store=vector_store,
        embedder=embedder,
        config=MemoryConfig(min_importance=0.3, min_confidence=0.4),
    )
    return ToolContext(user_id="alice", project_id="nova", memory_manager=manager)


@pytest.mark.asyncio
async def test_memory_tools_lifecycle(memory_tool_context):
    create_tool = MemoryCreateTool()
    search_tool = MemorySearchTool()
    update_tool = MemoryUpdateTool()
    list_tool = MemoryListTool()
    delete_tool = MemoryDeleteTool()

    # 1. Create Tool
    res_create = await create_tool.execute(
        {
            "content": "NOVA Agent uses React and Vite frontend.",
            "memory_type": "project",
            "importance": 0.85,
        },
        context=memory_tool_context,
    )
    assert res_create.success is True
    mem_id = res_create.output["memory_id"]
    assert mem_id is not None

    # 2. Search Tool
    res_search = await search_tool.execute(
        {"query": "What frontend does NOVA use?"},
        context=memory_tool_context,
    )
    assert res_search.success is True
    assert res_search.output["total"] >= 1
    assert "React" in res_search.output["memories"][0]["content"]

    # 3. List Tool
    res_list = await list_tool.execute({"memory_type": "project"}, context=memory_tool_context)
    assert res_list.success is True
    assert res_list.output["total"] >= 1

    # 4. Update Tool
    res_update = await update_tool.execute(
        {"memory_id": mem_id, "content": "NOVA Agent uses Next.js and Tailwind."},
        context=memory_tool_context,
    )
    assert res_update.success is True
    assert res_update.output["status"] == "updated"

    # 5. Delete Tool
    res_del = await delete_tool.execute({"memory_id": mem_id}, context=memory_tool_context)
    assert res_del.success is True
    assert res_del.output["status"] == "deleted"

    # 6. Search after delete should return zero active memories
    res_search_after = await search_tool.execute(
        {"query": "Next.js frontend"},
        context=memory_tool_context,
    )
    assert res_search_after.success is True
    assert res_search_after.output["total"] == 0

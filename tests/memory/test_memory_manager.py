"""Tests for MemoryManager facade and hybrid retrieval."""
import pytest
from agent.memory.manager import MemoryConfig, MemoryManager
from agent.memory.mock_store import (
    MockEmbeddingProvider,
    MockMemoryStore,
    MockVectorStore,
)
from agent.memory.types import MemorySourceType, MemoryType


@pytest.fixture
def memory_manager():
    store = MockMemoryStore()
    vector_store = MockVectorStore()
    embedder = MockEmbeddingProvider(dimensions=128)
    config = MemoryConfig(min_importance=0.4, min_confidence=0.5)
    return MemoryManager(
        store=store,
        vector_store=vector_store,
        embedder=embedder,
        config=config,
    )


@pytest.mark.asyncio
async def test_memorize_and_recall_flow(memory_manager):
    # Memorize
    mem_id = await memory_manager.memorize(
        content="NOVA backend is built with FastAPI and PostgreSQL.",
        memory_type=MemoryType.PROJECT,
        user_id="user_1",
        project_id="nova",
        source_type=MemorySourceType.USER_EXPLICIT,
    )
    assert mem_id is not None

    # Recall
    results = await memory_manager.recall(
        query="What backend framework does NOVA use?",
        user_id="user_1",
        project_id="nova",
        top_k=3,
        min_hybrid_score=0.1,
    )
    assert len(results) >= 1
    assert "FastAPI" in results[0].memory.content


@pytest.mark.asyncio
async def test_memorize_rejects_secrets(memory_manager):
    secret_text = "Here is my secret OpenAI API key: sk-1234567890abcdef1234567890abcdef"
    mem_id = await memory_manager.memorize(
        content=secret_text,
        memory_type=MemoryType.SEMANTIC,
        user_id="user_1",
    )
    assert mem_id is None


@pytest.mark.asyncio
async def test_user_isolation(memory_manager):
    await memory_manager.memorize(
        content="User A's private project is called Titan.",
        memory_type=MemoryType.PROJECT,
        user_id="user_a",
        source_type=MemorySourceType.USER_EXPLICIT,
    )

    # User B recalls
    res_b = await memory_manager.recall(
        query="Titan project",
        user_id="user_b",
        top_k=5,
    )
    assert len(res_b) == 0


@pytest.mark.asyncio
async def test_format_context_block(memory_manager):
    await memory_manager.memorize(
        content="User prefers TypeScript over JavaScript.",
        memory_type=MemoryType.PREFERENCE,
        user_id="user_1",
        source_type=MemorySourceType.USER_EXPLICIT,
    )

    results = await memory_manager.recall(
        query="TypeScript preference",
        user_id="user_1",
        top_k=1,
        min_hybrid_score=0.1,
    )

    context_block = await memory_manager.format_context_block(results)
    assert "<retrieved_memory>" in context_block
    assert "TypeScript" in context_block
    assert "</retrieved_memory>" in context_block


@pytest.mark.asyncio
async def test_explicit_memory_handling(memory_manager):
    msg = await memory_manager.handle_explicit_memory_request(
        text="Remember that our target release date is September 1st.",
        user_id="user_1",
        project_id="nova",
    )
    assert "I've remembered" in msg
    assert "September 1st" in msg


@pytest.mark.asyncio
async def test_disabled_memory_does_not_persist(memory_manager):
    memory_manager.config.enabled = False
    mem_id = await memory_manager.memorize(
        content="Test content when disabled.",
        memory_type=MemoryType.SEMANTIC,
        user_id="user_1",
    )
    assert mem_id is None

    recalled = await memory_manager.recall(query="Test", user_id="user_1")
    assert len(recalled) == 0

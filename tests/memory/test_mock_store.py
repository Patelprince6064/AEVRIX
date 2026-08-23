"""Tests for MockMemoryStore, MockEmbeddingProvider, and MockVectorStore."""
import pytest
from agent.memory.entry import MemoryEntry
from agent.memory.mock_store import (
    MockEmbeddingProvider,
    MockMemoryStore,
    MockVectorStore,
)
from agent.memory.types import MemoryStatus, MemoryType


@pytest.mark.asyncio
async def test_mock_embedding_provider():
    embedder = MockEmbeddingProvider(dimensions=128)
    assert embedder.dimensions == 128
    assert embedder.model_name == "mock-embedding-v1"

    vecs = await embedder.embed(["Hello world", "NOVA agent"])
    assert len(vecs) == 2
    assert len(vecs[0]) == 128
    assert len(vecs[1]) == 128

    # Deterministic test
    vecs2 = await embedder.embed(["Hello world"])
    assert vecs[0] == vecs2[0]


@pytest.mark.asyncio
async def test_mock_vector_store():
    vs = MockVectorStore()
    embedder = MockEmbeddingProvider(dimensions=64)

    v1 = await embedder.embed_one("Python programming language")
    v2 = await embedder.embed_one("JavaScript web framework")
    v3 = await embedder.embed_one("Python fast asyncio code")

    await vs.upsert("mem-1", v1, {"user_id": "u1", "topic": "python"})
    await vs.upsert("mem-2", v2, {"user_id": "u1", "topic": "js"})
    await vs.upsert("mem-3", v3, {"user_id": "u2", "topic": "python"})

    # Search with user filter
    q_vec = await embedder.embed_one("python development")
    results = await vs.search(q_vec, limit=5, filter_metadata={"user_id": "u1"})

    assert len(results) == 2
    assert all(r.metadata["user_id"] == "u1" for r in results)

    # Delete
    await vs.delete(["mem-1"])
    results_after = await vs.search(q_vec, limit=5, filter_metadata={"user_id": "u1"})
    assert len(results_after) == 1
    assert results_after[0].id == "mem-2"


@pytest.mark.asyncio
async def test_mock_memory_store_crud():
    store = MockMemoryStore()
    entry = MemoryEntry(
        id="m-1",
        user_id="user_a",
        project_id="proj_1",
        memory_type=MemoryType.PROJECT,
        content="Backend is using FastAPI.",
        importance=0.8,
    )

    # Add
    added_id = await store.add(entry)
    assert added_id == "m-1"

    # Get
    fetched = await store.get("m-1", user_id="user_a")
    assert fetched is not None
    assert fetched.content == "Backend is using FastAPI."

    # Isolation check: user_b cannot get user_a memory
    assert await store.get("m-1", user_id="user_b") is None

    # Update
    updated = await store.update("m-1", user_id="user_a", content="Backend is using Django.")
    assert updated is not None
    assert updated.content == "Backend is using Django."

    # Keyword Search
    res_kw = await store.search_keyword("Django", user_id="user_a")
    assert len(res_kw) == 1
    assert res_kw[0].id == "m-1"

    # Delete (soft delete)
    deleted = await store.delete("m-1", user_id="user_a")
    assert deleted is True

    # List active memories should be empty
    active_list = await store.list(user_id="user_a", status=MemoryStatus.ACTIVE)
    assert len(active_list) == 0

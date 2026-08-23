"""Tests for HybridRetriever and MemoryService retrieval with SQLite DB."""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from agent.memory.mock_store import MockEmbeddingProvider
from backend.app.db.repositories.memory_repo import MemoryRepository
from backend.app.memory.retriever import HybridRetriever
from backend.app.memory.service import MemoryService
from backend.app.memory.sqlite_vector_store import SQLiteVectorStore


@pytest.mark.asyncio
async def test_hybrid_retriever_with_db(test_session: AsyncSession):
    repo = MemoryRepository(test_session)
    vector_store = SQLiteVectorStore(test_session)
    embedder = MockEmbeddingProvider(dimensions=64)

    retriever = HybridRetriever(
        memory_repo=repo,
        vector_store=vector_store,
        embedder=embedder,
    )

    # Insert test memories
    mem1 = await repo.create(
        user_id="alice",
        content="NOVA Agent is built with FastAPI backend.",
        memory_type="project",
        project_id="nova",
        importance=0.9,
    )
    vec1 = await embedder.embed_one(mem1.content)
    await vector_store.upsert(mem1.id, vec1, {"user_id": "alice", "project_id": "nova"})

    mem2 = await repo.create(
        user_id="alice",
        content="Alice prefers dark theme and concise explanations.",
        memory_type="preference",
        importance=0.8,
    )
    vec2 = await embedder.embed_one(mem2.content)
    await vector_store.upsert(mem2.id, vec2, {"user_id": "alice"})

    # User Bob's private memory
    mem_bob = await repo.create(
        user_id="bob",
        content="Bob's secret project is Titan.",
        memory_type="project",
        importance=0.9,
    )
    vec_bob = await embedder.embed_one(mem_bob.content)
    await vector_store.upsert(mem_bob.id, vec_bob, {"user_id": "bob"})

    # Test retrieval for Alice
    results_alice = await retriever.retrieve(
        query="What backend framework is used for NOVA?",
        user_id="alice",
        project_id="nova",
        top_k=5,
    )

    assert len(results_alice) >= 1
    assert any("FastAPI" in r.memory.content for r in results_alice)
    assert not any("Bob" in r.memory.content for r in results_alice)

    # Test retrieval for Bob
    results_bob = await retriever.retrieve(
        query="What is my project?",
        user_id="bob",
        top_k=5,
    )
    assert len(results_bob) == 1
    assert "Titan" in results_bob[0].memory.content


@pytest.mark.asyncio
async def test_memory_service_crud_and_context(test_session: AsyncSession):
    embedder = MockEmbeddingProvider(dimensions=64)
    vector_store = SQLiteVectorStore(test_session)
    service = MemoryService(test_session, embedder=embedder, vector_store=vector_store)

    # Create memory via service
    mem = await service.create_memory(
        content="NOVA uses PostgreSQL in production.",
        user_id="dev_user",
        memory_type="project",
        source_type="user_explicit",
    )
    assert mem is not None
    assert mem.content == "NOVA uses PostgreSQL in production."

    # Context retrieval block
    context_str = await service.retrieve_for_context(
        user_id="dev_user",
        query="database in production",
    )
    assert "PostgreSQL" in context_str

    # Delete memory
    deleted = await service.delete_memory(mem.id, user_id="dev_user")
    assert deleted is True

    # Re-retrieve should be empty
    context_after = await service.retrieve_for_context(
        user_id="dev_user",
        query="database in production",
    )
    assert context_after == ""

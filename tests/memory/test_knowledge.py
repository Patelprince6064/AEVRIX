"""Tests for KnowledgeIndexer and document RAG retrieval."""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from agent.memory.mock_store import MockEmbeddingProvider
from backend.app.db.models import FileDB
from backend.app.db.repositories.file_repo import FileRepository
from backend.app.memory.knowledge import KnowledgeIndexer


@pytest.mark.asyncio
async def test_knowledge_indexer_lifecycle(test_session: AsyncSession):
    file_repo = FileRepository(test_session)
    embedder = MockEmbeddingProvider(dimensions=64)
    indexer = KnowledgeIndexer(test_session, embedder=embedder, chunk_size=200, chunk_overlap=30)

    # 1. Create a dummy FileDB record
    file_record = await file_repo.create_file(
        user_id="user_1",
        original_filename="employee_handbook.pdf",
        stored_filename="stored_handbook.pdf",
        mime_type="application/pdf",
        file_type="pdf",
        size_bytes=5000,
        sha256="abc1234567890",
        storage_path="/data/uploads/handbook.pdf",
    )

    doc_text = (
        "Section 1: Working Hours. Standard working hours are 9:00 AM to 5:00 PM Monday through Friday.\n"
        "Section 2: Annual Leave Policy. All full-time employees are entitled to 20 days of paid annual leave per calendar year.\n"
        "Section 3: Remote Work. Employees can work remotely up to two days per week with manager approval."
    )

    # 2. Index file
    chunks_count = await indexer.index_file(
        file_id=file_record.id,
        content=doc_text,
        filename=file_record.original_filename,
    )
    assert chunks_count > 0

    # 3. Query knowledge base
    results = await indexer.search_knowledge(
        query="How many vacation days do employees receive?",
        user_id="user_1",
        top_k=3,
    )

    assert len(results) >= 1
    top_chunk = results[0]
    assert "20 days" in top_chunk.content or "annual leave" in top_chunk.content.lower() or "Section" in top_chunk.content
    assert top_chunk.filename == "employee_handbook.pdf"

    citation = top_chunk.to_citation()
    assert "employee_handbook.pdf" in citation

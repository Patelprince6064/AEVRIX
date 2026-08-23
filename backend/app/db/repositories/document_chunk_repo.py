"""Repository for DocumentChunkDB and DocumentEmbeddingDB persistence."""
import hashlib
import json
from typing import Any, Dict, List, Optional
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import DocumentChunkDB, DocumentEmbeddingDB


class DocumentChunkRepository:
    """Async repository for managing chunked document knowledge in the database."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_chunk(
        self,
        file_id: str,
        content: str,
        chunk_index: int = 0,
        page_number: Optional[int] = None,
    ) -> DocumentChunkDB:
        """Create and persist a single document chunk."""
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        chunk = DocumentChunkDB(
            file_id=file_id,
            page_number=page_number,
            chunk_index=chunk_index,
            content=content,
            content_hash=content_hash,
        )
        self.session.add(chunk)
        await self.session.flush()
        return chunk

    async def bulk_create_chunks(
        self,
        file_id: str,
        chunks_data: List[Dict[str, Any]],
    ) -> List[DocumentChunkDB]:
        """Bulk create document chunks."""
        created = []
        for idx, item in enumerate(chunks_data):
            content = item.get("content", "")
            page_num = item.get("page_number")
            c_index = item.get("chunk_index", idx)
            content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

            chunk = DocumentChunkDB(
                file_id=file_id,
                page_number=page_num,
                chunk_index=c_index,
                content=content,
                content_hash=content_hash,
            )
            self.session.add(chunk)
            created.append(chunk)

        await self.session.flush()
        return created

    async def get_chunks_by_file(self, file_id: str) -> List[DocumentChunkDB]:
        """Get all chunks for a specific file ordered by chunk_index."""
        stmt = (
            select(DocumentChunkDB)
            .where(DocumentChunkDB.file_id == file_id)
            .order_by(DocumentChunkDB.chunk_index)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def delete_chunks_by_file(self, file_id: str) -> int:
        """Delete all chunks for a specific file."""
        stmt = delete(DocumentChunkDB).where(DocumentChunkDB.file_id == file_id)
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount

    async def upsert_chunk_embedding(
        self,
        chunk_id: str,
        embedding_vec: List[float],
        model: str = "mock-embedding-v1",
        status: str = "ready",
    ) -> DocumentEmbeddingDB:
        """Upsert a vector embedding for a document chunk."""
        stmt = select(DocumentEmbeddingDB).where(DocumentEmbeddingDB.chunk_id == chunk_id)
        result = await self.session.execute(stmt)
        emb = result.scalar_one_or_none()

        json_str = json.dumps(embedding_vec)
        if emb:
            emb.embedding = json_str
            emb.model = model
            emb.embedding_status = status
        else:
            emb = DocumentEmbeddingDB(
                chunk_id=chunk_id,
                embedding=json_str,
                model=model,
                embedding_status=status,
            )
            self.session.add(emb)

        await self.session.flush()
        return emb

    async def get_chunk_by_id(self, chunk_id: str) -> Optional[DocumentChunkDB]:
        """Fetch a single chunk by ID."""
        stmt = select(DocumentChunkDB).where(DocumentChunkDB.id == chunk_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

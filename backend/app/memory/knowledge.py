"""Knowledge retrieval and indexing system for uploaded documents and files."""
import json
import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agent.memory.base import EmbeddingProvider
from backend.app.db.models import DocumentChunkDB, DocumentEmbeddingDB, FileDB
from backend.app.db.repositories.document_chunk_repo import DocumentChunkRepository

logger = logging.getLogger("nova.memory.knowledge")


@dataclass
class RetrievedChunk:
    """Document chunk retrieved via semantic search with full provenance citations."""
    chunk_id: str
    file_id: str
    filename: str
    page_number: Optional[int]
    chunk_index: int
    content: str
    similarity_score: float

    def to_citation(self) -> str:
        """Format chunk provenance as a human-readable citation."""
        page_str = f", page {self.page_number}" if self.page_number else ""
        return f"Source: {self.filename}{page_str} (relevance: {self.similarity_score:.2f})"


class KnowledgeIndexer:
    """Chunks documents, computes dense embeddings, and performs semantic knowledge retrieval."""

    def __init__(
        self,
        session: AsyncSession,
        embedder: EmbeddingProvider,
        chunk_repo: Optional[DocumentChunkRepository] = None,
        chunk_size: int = 800,
        chunk_overlap: int = 100,
    ):
        self.session = session
        self.embedder = embedder
        self.chunk_repo = chunk_repo or DocumentChunkRepository(session)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_text(self, text: str, page_number: Optional[int] = None) -> List[Dict[str, Any]]:
        """Split text into overlapping character chunks."""
        if not text:
            return []

        chunks = []
        start = 0
        text_len = len(text)
        index = 0

        while start < text_len:
            end = min(start + self.chunk_size, text_len)
            chunk_str = text[start:end].strip()
            if chunk_str:
                chunks.append({
                    "content": chunk_str,
                    "page_number": page_number,
                    "chunk_index": index,
                })
                index += 1

            if end >= text_len:
                break
            start += self.chunk_size - self.chunk_overlap

        return chunks

    async def index_file(self, file_id: str, content: str, filename: str) -> int:
        """Chunk and embed an entire document for semantic knowledge queries."""
        # 1. Delete any existing chunks for this file
        await self.chunk_repo.delete_chunks_by_file(file_id)

        # 2. Chunk text
        chunks_data = self.chunk_text(content)
        if not chunks_data:
            return 0

        created_chunks = await self.chunk_repo.bulk_create_chunks(file_id, chunks_data)

        # 3. Compute and store embeddings for all chunks
        texts = [c.content for c in created_chunks]
        embeddings = await self.embedder.embed(texts)

        for chunk_db, emb_vec in zip(created_chunks, embeddings):
            await self.chunk_repo.upsert_chunk_embedding(
                chunk_id=chunk_db.id,
                embedding_vec=emb_vec,
                model=self.embedder.model_name,
            )

        logger.info(f"Indexed {len(created_chunks)} chunks for file {filename} (id={file_id})")
        return len(created_chunks)

    async def search_knowledge(
        self,
        query: str,
        user_id: str,
        file_ids: Optional[List[str]] = None,
        top_k: int = 5,
        min_similarity: float = 0.35,
    ) -> List[RetrievedChunk]:
        """Perform semantic search across document chunks with citation provenance."""
        if not query.strip():
            return []

        query_vec = np.array(await self.embedder.embed_one(query.strip()), dtype=np.float32)
        q_norm = np.linalg.norm(query_vec) or 1.0

        # Query chunks with their embeddings and file metadata
        stmt = (
            select(DocumentChunkDB, DocumentEmbeddingDB, FileDB)
            .join(DocumentEmbeddingDB, DocumentChunkDB.id == DocumentEmbeddingDB.chunk_id)
            .join(FileDB, DocumentChunkDB.file_id == FileDB.id)
            .where(FileDB.user_id == user_id, FileDB.status != "deleted")
        )

        if file_ids:
            stmt = stmt.where(FileDB.id.in_(file_ids))

        result = await self.session.execute(stmt)
        rows = result.all()

        scored: List[RetrievedChunk] = []
        for chunk_db, emb_db, file_db in rows:
            try:
                raw_emb = json.loads(emb_db.embedding)
                c_vec = np.array(raw_emb, dtype=np.float32)
                c_norm = np.linalg.norm(c_vec) or 1.0

                dot = float(np.dot(query_vec, c_vec))
                sim = max(0.0, min(1.0, (dot / (q_norm * c_norm) + 1.0) / 2.0))

                if sim >= min_similarity:
                    scored.append(
                        RetrievedChunk(
                            chunk_id=chunk_db.id,
                            file_id=file_db.id,
                            filename=file_db.original_filename,
                            page_number=chunk_db.page_number,
                            chunk_index=chunk_db.chunk_index,
                            content=chunk_db.content,
                            similarity_score=round(sim, 4),
                        )
                    )
            except Exception:
                continue

        scored.sort(key=lambda c: c.similarity_score, reverse=True)
        return scored[:top_k]

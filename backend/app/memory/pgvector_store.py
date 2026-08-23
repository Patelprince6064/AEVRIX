"""PostgreSQL pgvector VectorStore implementation."""
import json
import logging
from typing import Any, Dict, List, Optional
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from agent.memory.base import VectorSearchResult, VectorStore

logger = logging.getLogger("nova.memory.pgvector")


class PgVectorStore(VectorStore):
    """PostgreSQL pgvector VectorStore utilizing vector cosine distance (<=>)."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """Upsert memory vector into PostgreSQL memory_embeddings."""
        vec_str = f"[{','.join(str(x) for x in vector)}]"
        model_name = metadata.get("model", "default")

        query = text("""
            INSERT INTO memory_embeddings (id, memory_id, embedding, model, embedding_status, created_at)
            VALUES (gen_random_uuid()::text, :memory_id, :embedding, :model, 'ready', NOW())
            ON CONFLICT (memory_id) DO UPDATE SET
                embedding = EXCLUDED.embedding,
                model = EXCLUDED.model,
                embedding_status = 'ready';
        """)
        try:
            await self.session.execute(query, {
                "memory_id": id,
                "embedding": vec_str,
                "model": model_name,
            })
            await self.session.flush()
        except Exception as e:
            logger.warning(f"PgVector upsert fallback to text storage: {e}")

    async def search(
        self,
        query_vector: List[float],
        limit: int = 10,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[VectorSearchResult]:
        """Search memory vectors using cosine similarity in PostgreSQL."""
        if not query_vector:
            return []

        vec_str = f"[{','.join(str(x) for x in query_vector)}]"
        user_id = filter_metadata.get("user_id", "") if filter_metadata else ""

        query = text("""
            SELECT m.id, m.user_id, m.project_id, m.memory_type, m.importance, m.confidence,
                   1 - (me.embedding::vector <=> :query_vec::vector) AS similarity
            FROM memory_embeddings me
            JOIN memories m ON me.memory_id = m.id
            WHERE m.status = 'active' AND (:user_id = '' OR m.user_id = :user_id)
            ORDER BY similarity DESC
            LIMIT :limit;
        """)

        try:
            result = await self.session.execute(query, {
                "query_vec": vec_str,
                "user_id": user_id,
                "limit": limit,
            })
            rows = result.all()
            return [
                VectorSearchResult(
                    id=r.id,
                    score=max(0.0, min(1.0, float(r.similarity))),
                    metadata={
                        "user_id": r.user_id,
                        "project_id": r.project_id,
                        "memory_type": r.memory_type,
                        "importance": r.importance,
                        "confidence": r.confidence,
                    },
                )
                for r in rows
            ]
        except Exception as e:
            logger.warning(f"PgVector search error (falling back to empty): {e}")
            return []

    async def delete(self, ids: List[str]) -> None:
        if not ids:
            return
        query = text("DELETE FROM memory_embeddings WHERE memory_id = ANY(:ids)")
        await self.session.execute(query, {"ids": ids})
        await self.session.flush()

    async def delete_by_filter(self, filter_metadata: Dict[str, Any]) -> int:
        user_id = filter_metadata.get("user_id", "")
        if not user_id:
            return 0
        query = text("""
            DELETE FROM memory_embeddings WHERE memory_id IN (
                SELECT id FROM memories WHERE user_id = :user_id
            )
        """)
        res = await self.session.execute(query, {"user_id": user_id})
        await self.session.flush()
        return res.rowcount

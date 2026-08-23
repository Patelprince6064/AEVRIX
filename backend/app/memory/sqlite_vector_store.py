"""SQLite-backed VectorStore using JSON vector serialization and numpy cosine similarity."""
import json
import math
from typing import Any, Dict, List, Optional
import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from agent.memory.base import VectorSearchResult, VectorStore
from backend.app.db.models import DocumentEmbeddingDB, MemoryDB, MemoryEmbeddingDB


class SQLiteVectorStore(VectorStore):
    """Vector store persisted in SQLite tables (memory_embeddings & document_embeddings)."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """Upsert vector for a memory entry."""
        stmt = select(MemoryEmbeddingDB).where(MemoryEmbeddingDB.memory_id == id)
        result = await self.session.execute(stmt)
        emb = result.scalar_one_or_none()

        json_str = json.dumps(vector)
        model_name = metadata.get("model", "default")

        if emb:
            emb.embedding = json_str
            emb.model = model_name
            emb.embedding_status = "ready"
        else:
            emb = MemoryEmbeddingDB(
                memory_id=id,
                embedding=json_str,
                model=model_name,
                embedding_status="ready",
            )
            self.session.add(emb)

        await self.session.flush()

    async def search(
        self,
        query_vector: List[float],
        limit: int = 10,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[VectorSearchResult]:
        """Search memory vectors using cosine similarity with numpy."""
        if not query_vector:
            return []

        # Join memory_embeddings with memories to filter by user_id and active status
        stmt = (
            select(MemoryEmbeddingDB, MemoryDB)
            .join(MemoryDB, MemoryEmbeddingDB.memory_id == MemoryDB.id)
            .where(MemoryDB.status == "active")
        )

        user_id = filter_metadata.get("user_id") if filter_metadata else None
        if user_id:
            stmt = stmt.where(MemoryDB.user_id == user_id)

        project_id = filter_metadata.get("project_id") if filter_metadata else None
        if project_id:
            stmt = stmt.where(MemoryDB.project_id == project_id)

        result = await self.session.execute(stmt)
        rows = result.all()

        if not rows:
            return []

        q_vec = np.array(query_vector, dtype=np.float32)
        q_norm = np.linalg.norm(q_vec) or 1.0

        scored = []
        for emb_db, mem_db in rows:
            try:
                raw_vec = json.loads(emb_db.embedding)
                v_vec = np.array(raw_vec, dtype=np.float32)
                v_norm = np.linalg.norm(v_vec) or 1.0

                dot = float(np.dot(q_vec, v_vec))
                # Normalize cosine similarity to [0.0, 1.0]
                cos_sim = max(0.0, min(1.0, (dot / (q_norm * v_norm) + 1.0) / 2.0))

                meta = {
                    "user_id": mem_db.user_id,
                    "project_id": mem_db.project_id,
                    "memory_type": mem_db.memory_type,
                    "importance": mem_db.importance,
                    "confidence": mem_db.confidence,
                }
                scored.append(VectorSearchResult(id=mem_db.id, score=round(cos_sim, 4), metadata=meta))
            except Exception:
                continue

        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:limit]

    async def delete(self, ids: List[str]) -> None:
        """Delete embedding records by memory_ids."""
        if not ids:
            return
        stmt = delete(MemoryEmbeddingDB).where(MemoryEmbeddingDB.memory_id.in_(ids))
        await self.session.execute(stmt)
        await self.session.flush()

    async def delete_by_filter(self, filter_metadata: Dict[str, Any]) -> int:
        """Delete vectors matching user_id or project_id."""
        user_id = filter_metadata.get("user_id")
        if not user_id:
            return 0

        sub_stmt = select(MemoryDB.id).where(MemoryDB.user_id == user_id)
        if filter_metadata.get("project_id"):
            sub_stmt = sub_stmt.where(MemoryDB.project_id == filter_metadata["project_id"])

        mem_ids = (await self.session.execute(sub_stmt)).scalars().all()
        if mem_ids:
            await self.delete(list(mem_ids))
            return len(mem_ids)
        return 0

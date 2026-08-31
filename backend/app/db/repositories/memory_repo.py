"""Repository for MemoryDB, MemorySourceDB, and MemoryEmbeddingDB persistence."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import MemoryDB, MemoryEmbeddingDB, MemorySourceDB


class MemoryRepository:
    """Async repository for managing persisted memories in the database."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        user_id: str,
        content: str,
        memory_type: str = "semantic",
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        summary: Optional[str] = None,
        importance: float = 0.5,
        confidence: float = 0.8,
        status: str = "active",
        expires_at: Optional[datetime] = None,
        meta_info: Optional[Dict[str, Any]] = None,
        source_type: str = "agent_generated",
        source_id: Optional[str] = None,
        source_text: Optional[str] = None,
        memory_id: Optional[str] = None,
    ) -> MemoryDB:
        """Create and persist a new MemoryDB record with its source."""
        memory = MemoryDB(
            user_id=user_id,
            project_id=project_id,
            conversation_id=conversation_id,
            memory_type=memory_type,
            content=content,
            summary=summary,
            importance=importance,
            confidence=confidence,
            status=status,
            expires_at=expires_at,
            meta_info=json.dumps(meta_info or {}),
        )
        if memory_id:
            memory.id = memory_id

        self.session.add(memory)
        await self.session.flush()

        # Add initial provenance source
        source = MemorySourceDB(
            memory_id=memory.id,
            source_type=source_type,
            source_id=source_id,
            source_text=source_text,
        )
        self.session.add(source)
        await self.session.flush()
        await self.session.refresh(memory)
        return memory

    async def get_by_id(self, memory_id: str, user_id: str) -> Optional[MemoryDB]:
        """Fetch memory by ID enforcing user isolation."""
        stmt = select(MemoryDB).where(
            MemoryDB.id == memory_id,
            MemoryDB.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update(
        self,
        memory_id: str,
        user_id: str,
        **fields: Any,
    ) -> Optional[MemoryDB]:
        """Update fields of an existing memory."""
        memory = await self.get_by_id(memory_id, user_id)
        if not memory:
            return None

        for k, v in fields.items():
            if hasattr(memory, k):
                if k == "meta_info" and isinstance(v, dict):
                    v = json.dumps(v)
                setattr(memory, k, v)

        memory.updated_at = datetime.now(tz=timezone.utc)
        await self.session.flush()
        await self.session.refresh(memory)
        return memory

    async def soft_delete(self, memory_id: str, user_id: str) -> bool:
        """Soft-delete memory (set status to 'deleted')."""
        memory = await self.get_by_id(memory_id, user_id)
        if not memory:
            return False
        memory.status = "deleted"
        memory.updated_at = datetime.now(tz=timezone.utc)
        await self.session.flush()
        return True

    async def list_memories(
        self,
        user_id: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        memory_type: Optional[str] = None,
        status: Optional[str] = "active",
        limit: int = 50,
        offset: int = 0,
    ) -> List[MemoryDB]:
        """List memories matching filters for a given user."""
        stmt = select(MemoryDB).where(MemoryDB.user_id == user_id)

        if status is not None:
            stmt = stmt.where(MemoryDB.status == status)
        if project_id is not None:
            stmt = stmt.where(MemoryDB.project_id == project_id)
        if conversation_id is not None:
            stmt = stmt.where(MemoryDB.conversation_id == conversation_id)
        if memory_type is not None:
            stmt = stmt.where(MemoryDB.memory_type == memory_type)

        stmt = stmt.order_by(MemoryDB.updated_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def search_keyword(
        self,
        query: str,
        user_id: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[MemoryDB]:
        """Search active memories by keyword match in content or summary."""
        pattern = f"%{query}%"
        stmt = select(MemoryDB).where(
            MemoryDB.user_id == user_id,
            MemoryDB.status == "active",
            or_(
                MemoryDB.content.ilike(pattern),
                MemoryDB.summary.ilike(pattern),
            ),
        )

        if project_id is not None:
            stmt = stmt.where(MemoryDB.project_id == project_id)
        if conversation_id is not None:
            stmt = stmt.where(MemoryDB.conversation_id == conversation_id)

        stmt = stmt.order_by(MemoryDB.importance.desc()).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def upsert_embedding(
        self,
        memory_id: str,
        embedding_vec: List[float],
        model: str = "mock-embedding-v1",
        status: str = "ready",
    ) -> MemoryEmbeddingDB:
        """Upsert a vector embedding record for a memory."""
        stmt = select(MemoryEmbeddingDB).where(MemoryEmbeddingDB.memory_id == memory_id)
        result = await self.session.execute(stmt)
        emb = result.scalar_one_or_none()

        json_str = json.dumps(embedding_vec)
        if emb:
            emb.embedding = json_str
            emb.model = model
            emb.embedding_status = status
        else:
            emb = MemoryEmbeddingDB(
                memory_id=memory_id,
                embedding=json_str,
                model=model,
                embedding_status=status,
            )
            self.session.add(emb)

        await self.session.flush()
        return emb

    async def get_embedding(self, memory_id: str) -> Optional[List[float]]:
        """Retrieve embedding vector for a memory."""
        stmt = select(MemoryEmbeddingDB).where(MemoryEmbeddingDB.memory_id == memory_id)
        result = await self.session.execute(stmt)
        emb = result.scalar_one_or_none()
        if emb and emb.embedding:
            try:
                return json.loads(emb.embedding)
            except Exception:
                return None
        return None

    async def count_user_memories(self, user_id: str, status: Optional[str] = "active") -> int:
        """Count total memories for a user."""
        stmt = select(func.count(MemoryDB.id)).where(MemoryDB.user_id == user_id)
        if status is not None:
            stmt = stmt.where(MemoryDB.status == status)
        result = await self.session.execute(stmt)
        return result.scalar() or 0

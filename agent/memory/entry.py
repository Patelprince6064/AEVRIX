"""MemoryEntry and MemorySource models for AEVRIX Agent Memory."""
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from agent.memory.types import MemoryAuditAction, MemoryImportance, MemorySourceType, MemoryStatus, MemoryType  # pyright: ignore[reportMissingImports]


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class MemorySource:
    """Provenance tracking record for where a memory originated."""
    id: str = field(default_factory=generate_uuid)
    memory_id: str = ""
    source_type: MemorySourceType = MemorySourceType.AGENT_GENERATED
    source_id: Optional[str] = None
    source_text: Optional[str] = None
    created_at: datetime = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "memory_id": self.memory_id,
            "source_type": self.source_type.value if isinstance(self.source_type, MemorySourceType) else str(self.source_type),
            "source_id": self.source_id,
            "source_text": self.source_text,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemorySource":
        created_at = (
            datetime.fromisoformat(data["created_at"])
            if "created_at" in data and isinstance(data["created_at"], str)
            else utc_now()
        )
        st = data.get("source_type", MemorySourceType.AGENT_GENERATED)
        source_type = MemorySourceType(st) if st in [e.value for e in MemorySourceType] else MemorySourceType.AGENT_GENERATED
        return cls(
            id=data.get("id", generate_uuid()),
            memory_id=data.get("memory_id", ""),
            source_type=source_type,
            source_id=data.get("source_id"),
            source_text=data.get("source_text"),
            created_at=created_at,
        )


@dataclass
class MemoryAuditEntry:
    """Audit trail record for memory operations."""
    id: str = field(default_factory=generate_uuid)
    memory_id: str = ""
    user_id: str = ""
    action: MemoryAuditAction = MemoryAuditAction.CREATE
    source: str = ""
    details: str = ""
    created_at: datetime = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "memory_id": self.memory_id,
            "user_id": self.user_id,
            "action": self.action.value if isinstance(self.action, MemoryAuditAction) else str(self.action),
            "source": self.source,
            "details": self.details,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class MemoryEntry:
    """Core memory item representation in AEVRIX."""
    id: str = field(default_factory=generate_uuid)
    user_id: str = "default_user"
    project_id: Optional[str] = None
    conversation_id: Optional[str] = None
    memory_type: MemoryType = MemoryType.SEMANTIC
    content: str = ""
    summary: Optional[str] = None
    importance: float = 0.5   # 0.0 to 1.0
    confidence: float = 0.8   # 0.0 to 1.0
    status: MemoryStatus = MemoryStatus.ACTIVE
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    last_accessed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    sources: List[MemorySource] = field(default_factory=list)
    version: int = 1
    access_count: int = 0
    importance_level: MemoryImportance = MemoryImportance.MEDIUM

    def is_expired(self, now: Optional[datetime] = None) -> bool:
        """Check if memory has passed its expiration time."""
        if not self.expires_at:
            return False
        current_time = now or utc_now()
        expires = self.expires_at
        # Ensure both are timezone-aware or both are naive for comparison
        if expires.tzinfo is None and current_time.tzinfo is not None:
            expires = expires.replace(tzinfo=timezone.utc)
        elif expires.tzinfo is not None and current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=timezone.utc)
        return current_time > expires

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "project_id": self.project_id,
            "conversation_id": self.conversation_id,
            "memory_type": self.memory_type.value if isinstance(self.memory_type, MemoryType) else str(self.memory_type),
            "content": self.content,
            "summary": self.summary,
            "importance": self.importance,
            "confidence": self.confidence,
            "status": self.status.value if isinstance(self.status, MemoryStatus) else str(self.status),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "last_accessed_at": self.last_accessed_at.isoformat() if self.last_accessed_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "metadata": self.metadata,
            "sources": [s.to_dict() for s in self.sources],
            "version": self.version,
            "access_count": self.access_count,
            "importance_level": self.importance_level.value if isinstance(self.importance_level, MemoryImportance) else str(self.importance_level),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemoryEntry":
        created_at = (
            datetime.fromisoformat(data["created_at"])
            if "created_at" in data and isinstance(data["created_at"], str)
            else utc_now()
        )
        updated_at = (
            datetime.fromisoformat(data["updated_at"])
            if "updated_at" in data and isinstance(data["updated_at"], str)
            else utc_now()
        )
        last_accessed_at = (
            datetime.fromisoformat(data["last_accessed_at"])
            if data.get("last_accessed_at") and isinstance(data["last_accessed_at"], str)
            else None
        )
        expires_at = (
            datetime.fromisoformat(data["expires_at"])
            if data.get("expires_at") and isinstance(data["expires_at"], str)
            else None
        )

        mt = data.get("memory_type", MemoryType.SEMANTIC)
        memory_type = MemoryType(mt) if mt in [e.value for e in MemoryType] else MemoryType.SEMANTIC

        st = data.get("status", MemoryStatus.ACTIVE)
        status = MemoryStatus(st) if st in [e.value for e in MemoryStatus] else MemoryStatus.ACTIVE

        il = data.get("importance_level", MemoryImportance.MEDIUM)
        importance_level = MemoryImportance(il) if il in [e.value for e in MemoryImportance] else MemoryImportance.MEDIUM

        sources = [
            MemorySource.from_dict(s) if isinstance(s, dict) else s
            for s in data.get("sources", [])
        ]

        return cls(
            id=data.get("id", generate_uuid()),
            user_id=data.get("user_id", "default_user"),
            project_id=data.get("project_id"),
            conversation_id=data.get("conversation_id"),
            memory_type=memory_type,
            content=data.get("content", ""),
            summary=data.get("summary"),
            importance=float(data.get("importance", 0.5)),
            confidence=float(data.get("confidence", 0.8)),
            status=status,
            created_at=created_at,
            updated_at=updated_at,
            last_accessed_at=last_accessed_at,
            expires_at=expires_at,
            metadata=data.get("metadata", {}),
            sources=sources,
            version=int(data.get("version", 1)),
            access_count=int(data.get("access_count", 0)),
            importance_level=importance_level,
        )

"""Enhanced memory system with types, importance, confidence, conflicts, and expiration."""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nova.intelligence.memory_enhanced")


class EnhancedMemoryType(str, Enum):
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PREFERENCE = "preference"
    PROJECT = "project"
    TASK = "task"
    WORKFLOW = "workflow"
    DOCUMENT = "document"
    TEMPORARY = "temporary"


class MemoryConflictResolution(str, Enum):
    KEEP_NEW = "keep_new"
    KEEP_OLD = "keep_old"
    MERGE = "merge"
    MARK_SUPERSEDED = "mark_superseded"


@dataclass
class EnhancedMemory:
    id: str
    owner_id: str
    scope: str
    memory_type: EnhancedMemoryType
    content: str
    confidence: float = 0.8
    importance: float = 0.5
    source: str = "agent_generated"
    created_at: str = ""
    updated_at: str = ""
    last_confirmed_at: Optional[str] = None
    expires_at: Optional[str] = None
    status: str = "active"
    project_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        try:
            exp = datetime.fromisoformat(self.expires_at)
            return datetime.now(tz=timezone.utc) > exp
        except (ValueError, TypeError):
            return False

    def is_superseded(self) -> bool:
        return self.status == "superseded"


@dataclass
class MemoryConflict:
    existing_memory: EnhancedMemory
    new_memory: EnhancedMemory
    similarity_score: float
    resolution: Optional[MemoryConflictResolution] = None


class ImportanceScorer:
    """Scores memory importance based on multiple signals."""

    def score(
        self,
        content: str,
        memory_type: EnhancedMemoryType,
        source: str,
        is_explicit: bool = False,
        frequency: int = 1,
        user_confirmed: bool = False,
    ) -> float:
        base_score = 0.5

        type_bonuses = {
            EnhancedMemoryType.PREFERENCE: 0.25,
            EnhancedMemoryType.PROJECT: 0.20,
            EnhancedMemoryType.TASK: 0.15,
            EnhancedMemoryType.WORKFLOW: 0.15,
            EnhancedMemoryType.EPISODIC: 0.10,
            EnhancedMemoryType.SEMANTIC: 0.15,
            EnhancedMemoryType.DOCUMENT: 0.10,
            EnhancedMemoryType.TEMPORARY: -0.10,
        }
        base_score += type_bonuses.get(memory_type, 0)

        if is_explicit or source == "user_explicit":
            base_score += 0.25

        if user_confirmed:
            base_score += 0.15

        if frequency > 3:
            base_score += 0.10
        elif frequency > 1:
            base_score += 0.05

        important_keywords = ["important", "critical", "must", "always", "never", "decision", "architecture"]
        if any(kw in content.lower() for kw in important_keywords):
            base_score += 0.10

        return min(1.0, max(0.0, base_score))


class MemoryConfidenceManager:
    """Manages memory confidence levels."""

    def initial_confidence(self, source: str) -> float:
        confidence_map = {
            "user_explicit": 1.0,
            "verified": 0.95,
            "conversation": 0.75,
            "inferred": 0.60,
            "agent_generated": 0.70,
            "document": 0.80,
            "web_source": 0.65,
        }
        return confidence_map.get(source, 0.5)

    def update_confidence(
        self,
        current_confidence: float,
        confirmed: bool = False,
        contradicted: bool = False,
        times_accessed: int = 0,
    ) -> float:
        new_confidence = current_confidence
        if confirmed:
            new_confidence = min(1.0, current_confidence + 0.1)
        if contradicted:
            new_confidence = max(0.0, current_confidence - 0.2)
        if times_accessed > 5:
            new_confidence = min(1.0, current_confidence + 0.05)

        return round(new_confidence, 3)


class MemoryConflictResolver:
    """Detects and resolves memory conflicts."""

    def __init__(self, similarity_threshold: float = 0.80):
        self.similarity_threshold = similarity_threshold

    def detect_conflict(
        self,
        existing: EnhancedMemory,
        new_content: str,
    ) -> Optional[MemoryConflict]:
        existing_words = set(existing.content.lower().split())
        new_words = set(new_content.lower().split())

        if not existing_words or not new_words:
            return None

        intersection = existing_words & new_words
        union = existing_words | new_words
        similarity = len(intersection) / len(union) if union else 0.0

        if similarity < self.similarity_threshold:
            return None

        if existing.source == "user_explicit" and new_content.lower() != existing.content.lower():
            resolution = MemoryConflictResolution.KEEP_OLD
        elif similarity > 0.95:
            resolution = MemoryConflictResolution.MERGE
        else:
            resolution = MemoryConflictResolution.MARK_SUPERSEDED

        temp_new = EnhancedMemory(
            id="temp",
            owner_id=existing.owner_id,
            scope=existing.scope,
            memory_type=existing.memory_type,
            content=new_content,
        )

        return MemoryConflict(
            existing_memory=existing,
            new_memory=temp_new,
            similarity_score=similarity,
            resolution=resolution,
        )

    def resolve_conflict(self, conflict: MemoryConflict) -> Dict[str, Any]:
        resolution = conflict.resolution or MemoryConflictResolution.MARK_SUPERSEDED

        if resolution == MemoryConflictResolution.KEEP_NEW:
            return {
                "action": "archive_old",
                "old_id": conflict.existing_memory.id,
                "new_content": conflict.new_memory.content,
            }
        elif resolution == MemoryConflictResolution.KEEP_OLD:
            return {
                "action": "discard_new",
                "old_id": conflict.existing_memory.id,
                "reason": "existing explicit memory takes precedence",
            }
        elif resolution == MemoryConflictResolution.MERGE:
            return {
                "action": "update_existing",
                "old_id": conflict.existing_memory.id,
                "new_content": conflict.new_memory.content,
            }
        else:
            return {
                "action": "mark_superseded",
                "old_id": conflict.existing_memory.id,
                "new_content": conflict.new_memory.content,
            }


class MemoryExpirationManager:
    """Manages memory expiration and cleanup."""

    def __init__(self, temp_retention_hours: int = 24):
        self.temp_retention_hours = temp_retention_hours

    def set_expiration(
        self,
        memory_type: EnhancedMemoryType,
        custom_days: Optional[int] = None,
    ) -> Optional[datetime]:
        if custom_days:
            return datetime.now(tz=timezone.utc) + timedelta(days=custom_days)

        if memory_type == EnhancedMemoryType.TEMPORARY:
            return datetime.now(tz=timezone.utc) + timedelta(hours=self.temp_retention_hours)
        elif memory_type == EnhancedMemoryType.WORKFLOW:
            return datetime.now(tz=timezone.utc) + timedelta(days=90)
        elif memory_type == EnhancedMemoryType.TASK:
            return datetime.now(tz=timezone.utc) + timedelta(days=30)

        return None

    def find_expired(self, memories: List[EnhancedMemory]) -> List[EnhancedMemory]:
        return [m for m in memories if m.is_expired()]

    def cleanup_expired(self, memories: List[EnhancedMemory]) -> List[EnhancedMemory]:
        active = []
        expired = []
        for m in memories:
            if m.is_expired():
                m.status = "expired"
                expired.append(m)
            else:
                active.append(m)

        if expired:
            logger.info(f"Cleaned up {len(expired)} expired memories")
        return active

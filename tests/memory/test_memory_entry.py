"""Tests for MemoryEntry and MemorySource models."""
from datetime import datetime, timedelta, timezone
from agent.memory.entry import MemoryEntry, MemorySource
from agent.memory.types import MemorySourceType, MemoryStatus, MemoryType


def test_memory_source_to_dict_and_from_dict():
    source = MemorySource(
        memory_id="mem-123",
        source_type=MemorySourceType.USER_EXPLICIT,
        source_id="msg-456",
        source_text="Remember that I use Python.",
    )
    d = source.to_dict()
    assert d["memory_id"] == "mem-123"
    assert d["source_type"] == "user_explicit"
    assert d["source_id"] == "msg-456"

    restored = MemorySource.from_dict(d)
    assert restored.id == source.id
    assert restored.memory_id == "mem-123"
    assert restored.source_type == MemorySourceType.USER_EXPLICIT
    assert restored.source_text == "Remember that I use Python."


def test_memory_entry_lifecycle_and_serialization():
    source = MemorySource(memory_id="mem-1", source_type=MemorySourceType.DOCUMENT, source_id="doc-1")
    entry = MemoryEntry(
        id="mem-1",
        user_id="alice",
        project_id="nova",
        conversation_id="conv-99",
        memory_type=MemoryType.PROJECT,
        content="NOVA uses FastAPI for its backend.",
        importance=0.85,
        confidence=0.95,
        status=MemoryStatus.ACTIVE,
        sources=[source],
    )

    d = entry.to_dict()
    assert d["id"] == "mem-1"
    assert d["user_id"] == "alice"
    assert d["project_id"] == "nova"
    assert d["memory_type"] == "project"
    assert d["status"] == "active"
    assert len(d["sources"]) == 1

    restored = MemoryEntry.from_dict(d)
    assert restored.id == "mem-1"
    assert restored.user_id == "alice"
    assert restored.project_id == "nova"
    assert restored.memory_type == MemoryType.PROJECT
    assert restored.importance == 0.85
    assert restored.confidence == 0.95
    assert len(restored.sources) == 1
    assert restored.sources[0].source_type == MemorySourceType.DOCUMENT


def test_memory_expiration():
    now = datetime.now(tz=timezone.utc)
    entry_not_expired = MemoryEntry(
        content="Stable fact",
        expires_at=now + timedelta(days=10),
    )
    assert entry_not_expired.is_expired(now) is False

    entry_expired = MemoryEntry(
        content="Old temp fact",
        expires_at=now - timedelta(seconds=1),
    )
    assert entry_expired.is_expired(now) is True

    entry_no_expiration = MemoryEntry(content="Permanent fact")
    assert entry_no_expiration.is_expired(now) is False

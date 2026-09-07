"""Enums and type definitions for AEVRIX Memory System."""
from enum import Enum


class MemoryType(str, Enum):
    """Types of memory supported by AEVRIX."""
    WORKING = "working"          # Task-specific temporary working memory
    EPISODIC = "episodic"        # Past interactions, events, decisions
    SEMANTIC = "semantic"        # Stable facts, general knowledge about user/project
    PREFERENCE = "preference"    # Explicit user preferences
    PROJECT = "project"          # Project-specific architecture, constraints, decisions
    KNOWLEDGE = "knowledge"      # Extracted from uploaded documents and files
    PROCEDURAL = "procedural"    # Reusable ways of performing tasks
    CONVERSATIONAL = "conversational"  # Useful recent conversation context (expires)


class MemoryStatus(str, Enum):
    """Lifecycle status for memory records."""
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"


class MemorySourceType(str, Enum):
    """Origin of a stored memory for provenance tracking."""
    CONVERSATION = "conversation"
    MESSAGE = "message"
    DOCUMENT = "document"
    WEB_SOURCE = "web_source"
    USER_EXPLICIT = "user_explicit"
    AGENT_GENERATED = "agent_generated"
    SKILL = "skill"
    WORKFLOW = "workflow"
    SYSTEM = "system"


class MemoryImportance(str, Enum):
    """Importance levels for memory prioritization."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class MemoryAuditAction(str, Enum):
    """Audit trail action types for memory operations."""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    FORGET = "forget"
    SEARCH = "search"
    RETRIEVE = "retrieve"

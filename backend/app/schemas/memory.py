"""Pydantic validation schemas for Memory API endpoints."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MemoryCreateRequest(BaseModel):
    """Payload for creating a new memory record."""
    content: str = Field(..., min_length=1, max_length=2000, description="Memory content to store")
    memory_type: str = Field("semantic", description="working, episodic, semantic, preference, project, knowledge, procedural, conversational")
    project_id: Optional[str] = None
    conversation_id: Optional[str] = None
    importance: float = Field(0.8, ge=0.0, le=1.0)
    confidence: float = Field(1.0, ge=0.0, le=1.0)
    source_type: str = Field("user_explicit")
    meta_info: Optional[Dict[str, Any]] = None
    expires_days: Optional[int] = Field(None, ge=0, le=3650)


class MemoryUpdateRequest(BaseModel):
    """Payload for updating an existing memory record."""
    content: Optional[str] = Field(None, min_length=1, max_length=2000)
    importance: Optional[float] = Field(None, ge=0.0, le=1.0)
    summary: Optional[str] = None
    status: Optional[str] = None


class MemoryForgetRequest(BaseModel):
    """Payload for forgetting memories."""
    topic: Optional[str] = Field(None, description="Forget memories matching this topic")
    project_id: Optional[str] = Field(None, description="Forget all memories for this project")
    memory_id: Optional[str] = Field(None, description="Forget a specific memory by ID")
    forget_all: bool = Field(False, description="Forget all memories (use with caution)")


class MemorySourceResponse(BaseModel):
    id: str
    source_type: str
    source_id: Optional[str] = None
    source_text: Optional[str] = None
    created_at: datetime


class MemoryResponse(BaseModel):
    id: str
    user_id: str
    project_id: Optional[str] = None
    conversation_id: Optional[str] = None
    memory_type: str
    content: str
    summary: Optional[str] = None
    importance: float
    confidence: float
    importance_level: str = "medium"
    status: str
    version: int = 1
    access_count: int = 0
    created_at: datetime
    updated_at: datetime
    last_accessed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    sources: List[MemorySourceResponse] = []


class MemoryListResponse(BaseModel):
    total: int
    memories: List[MemoryResponse]


class MemorySearchItem(BaseModel):
    id: str
    content: str
    memory_type: str
    importance: float
    confidence: float
    semantic_score: float = 0.0
    keyword_score: float = 0.0
    hybrid_score: float = 0.0


class MemorySearchResponse(BaseModel):
    query: str
    total: int
    results: List[MemorySearchItem]


class MemorySettingsResponse(BaseModel):
    user_id: str
    enabled: bool
    automatic_memory: bool = True
    min_importance: float
    min_confidence: float
    max_memories: int
    max_memory_tokens: int = 2000
    updated_at: datetime


class MemorySettingsUpdateRequest(BaseModel):
    enabled: Optional[bool] = None
    automatic_memory: Optional[bool] = None
    min_importance: Optional[float] = Field(None, ge=0.0, le=1.0)
    min_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    max_memories: Optional[int] = Field(None, ge=1, le=50)
    max_memory_tokens: Optional[int] = Field(None, ge=100, le=10000)


class MemoryAuditLogResponse(BaseModel):
    id: str
    memory_id: Optional[str] = None
    user_id: str
    action: str
    source: str
    details: Optional[str] = None
    created_at: datetime


class MemoryAuditLogListResponse(BaseModel):
    total: int
    entries: List[MemoryAuditLogResponse]


class MemoryStatsResponse(BaseModel):
    total_memories: int
    active_memories: int
    type_distribution: Dict[str, int]
    audit_events: int


class MemoryForgetResponse(BaseModel):
    forgotten_count: int
    message: str

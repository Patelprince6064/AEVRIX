"""Phase 11 Intelligence request/response schemas."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class IntelligenceContextRequest:
    user_id: str = "default_user"
    user_message: str = ""
    project_id: Optional[str] = None
    conversation_id: Optional[str] = None
    conversation_history: Optional[List[Dict[str, str]]] = None
    system_instructions: str = ""
    retrieved_memories: Optional[str] = None
    retrieved_knowledge: Optional[str] = None
    task_history: Optional[str] = None
    project_context: Optional[str] = None
    user_preferences: Optional[str] = None


@dataclass
class IntelligenceContextResponse:
    intent_type: str
    intent_confidence: float
    task_complexity: str
    entities_count: int
    retrieval_queries: List[str]
    context_tokens: int
    was_compressed: bool
    confidence_level: str
    confidence_score: float
    should_ask_user: bool


@dataclass
class IntelligenceSearchRequest:
    query: str
    project_id: Optional[str] = None
    user_id: str = "default_user"
    source_type: Optional[str] = None
    document_ids: Optional[List[str]] = None
    top_k: int = 10


@dataclass
class IntelligenceRouteRequest:
    intent_type: str = "question"
    task_complexity: str = "simple"
    requires_tools: bool = False
    requires_multi_agent: bool = False
    available_agents: Optional[List[str]] = None
    available_tools: Optional[List[str]] = None
    context_size: int = 0


@dataclass
class IntelligencePlanRequest:
    goal: str
    complexity: str = "simple"
    available_agents: Optional[List[str]] = None
    available_tools: Optional[List[str]] = None

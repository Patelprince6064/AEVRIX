"""Phase 11 Intelligence API routes."""
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.core.config import get_settings

logger = logging.getLogger("nova.api.intelligence")
router = APIRouter(prefix="/intelligence", tags=["intelligence"])


# ─── Request/Response Schemas ────────────────────────────────────────────────

class ContextRequestSchema(BaseModel):
    user_id: str = "default_user"
    user_message: str
    project_id: Optional[str] = None
    conversation_id: Optional[str] = None
    conversation_history: Optional[List[Dict[str, str]]] = None
    system_instructions: str = ""
    retrieved_memories: Optional[str] = None
    retrieved_knowledge: Optional[str] = None
    task_history: Optional[str] = None
    project_context: Optional[str] = None
    user_preferences: Optional[str] = None


class ContextResponseSchema(BaseModel):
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


class SearchRequestSchema(BaseModel):
    query: str
    project_id: Optional[str] = None
    user_id: str = "default_user"
    source_type: Optional[str] = None
    document_ids: Optional[List[str]] = None
    top_k: int = 10


class SearchResultSchema(BaseModel):
    chunk_id: str
    document_id: str
    content: str
    final_score: float
    semantic_score: float
    keyword_score: float
    source_type: str = ""
    source_title: str = ""


class SearchResponseSchema(BaseModel):
    query: str
    results: List[SearchResultSchema]
    total_candidates: int
    search_mode: str


class RouteRequestSchema(BaseModel):
    intent_type: str = "question"
    task_complexity: str = "simple"
    requires_tools: bool = False
    requires_multi_agent: bool = False
    available_agents: Optional[List[str]] = None
    available_tools: Optional[List[str]] = None
    context_size: int = 0


class RouteResponseSchema(BaseModel):
    agent: str
    model: Optional[str]
    tools: List[str]
    strategy: str
    complexity: str
    confidence: float
    reasoning: str
    requires_approval: bool


class PlanRequestSchema(BaseModel):
    goal: str
    complexity: str = "simple"
    available_agents: Optional[List[str]] = None
    available_tools: Optional[List[str]] = None


class PlanStepSchema(BaseModel):
    step_id: str
    description: str
    agent_type: str
    tools: List[str]
    dependencies: List[str]
    estimated_duration: float
    risk_level: str


class PlanResponseSchema(BaseModel):
    plan_id: str
    steps: List[PlanStepSchema]
    complexity: str
    estimated_total_duration: float
    quality_score: float


class StatsResponseSchema(BaseModel):
    telemetry: Dict[str, Any]
    cache: Dict[str, Any]
    knowledge_graph: Dict[str, Any]
    agent_performance: Dict[str, Any]
    tool_performance: Dict[str, Any]
    projects: List[str]


class PersonalizationRequestSchema(BaseModel):
    content: str
    user_id: str = "default_user"
    task_type: str = "general"
    explicit_style: Optional[str] = None


class PersonalizationResponseSchema(BaseModel):
    content: str
    style_applied: str
    adaptations: List[str]


class SafetyCheckRequestSchema(BaseModel):
    content: str
    source: str = "external"
    check_type: str = "memory"


class SafetyCheckResponseSchema(BaseModel):
    allowed: bool
    reason: str
    risk_level: str
    detected_threats: List[str]


class FeedbackRequestSchema(BaseModel):
    user_id: str = "default_user"
    task_id: Optional[str] = None
    rating: Optional[int] = None
    feedback_type: str = "general"
    content: Optional[str] = None


class IntelligenceDashboardSchema(BaseModel):
    retrieval_quality: float
    task_success: float
    verification_pass: float
    average_context_tokens: int
    cache_hit_rate: float
    total_agents: int
    total_tools: int
    personalization_applied: int


# ─── Endpoints ───────────────────────────────────────────────────────────────

@router.post("/context", response_model=ContextResponseSchema)
async def build_context(request: ContextRequestSchema):
    """Build optimized context for agent execution."""
    from backend.app.intelligence.service import IntelligenceService
    service = IntelligenceService()

    response = await service.process_query(
        user_id=request.user_id,
        query=request.user_message,
        project_id=request.project_id,
        conversation_id=request.conversation_id,
        conversation_history=request.conversation_history,
        system_instructions=request.system_instructions,
        retrieved_memories=request.retrieved_memories,
        retrieved_knowledge=request.retrieved_knowledge,
        task_history=request.task_history,
        project_context=request.project_context,
        user_preferences=request.user_preferences,
    )

    return ContextResponseSchema(
        intent_type=response.intent.intent_type.value if hasattr(response.intent.intent_type, 'value') else str(response.intent.intent_type),
        intent_confidence=response.intent.confidence,
        task_complexity=response.intent.task_complexity.value if hasattr(response.intent.task_complexity, 'value') else str(response.intent.task_complexity),
        entities_count=len(response.entities.entities) if response.entities else 0,
        retrieval_queries=response.retrieval_queries,
        context_tokens=response.context_package.total_estimated_tokens,
        was_compressed=response.context_package.was_compressed,
        confidence_level=response.confidence.level.value if hasattr(response.confidence.level, 'value') else str(response.confidence.level),
        confidence_score=response.confidence.overall_confidence,
        should_ask_user=response.confidence.should_ask_user,
    )


@router.post("/search", response_model=SearchResponseSchema)
async def hybrid_search(request: SearchRequestSchema):
    """Perform hybrid RAG search."""
    from backend.app.intelligence.hybrid_rag import HybridRAGEngine
    engine = HybridRAGEngine()

    result = await engine.search(
        query=request.query,
        project_id=request.project_id,
        user_id=request.user_id,
        source_type=request.source_type,
        document_ids=request.document_ids,
        top_k=request.top_k,
    )

    return SearchResponseSchema(
        query=result.query,
        results=[
            SearchResultSchema(
                chunk_id=r.chunk_id,
                document_id=r.document_id,
                content=r.content,
                final_score=r.final_score,
                semantic_score=r.semantic_score,
                keyword_score=r.keyword_score,
                source_type=r.source_type,
                source_title=r.source_title,
            )
            for r in result.results
        ],
        total_candidates=result.total_candidates,
        search_mode=result.search_mode.value,
    )


@router.post("/route", response_model=RouteResponseSchema)
async def route_task(request: RouteRequestSchema):
    """Route task to appropriate agent, model, and strategy."""
    from backend.app.intelligence.adaptive_router import AdaptiveRouter
    from backend.app.intelligence.intent import IntentResult, TaskComplexity

    intent = IntentResult(
        intent_type=request.intent_type,
        confidence=0.8,
        task_complexity=TaskComplexity(request.task_complexity),
        requires_tools=request.requires_tools,
        requires_multi_agent=request.requires_multi_agent,
    )

    router_instance = AdaptiveRouter()
    decision = router_instance.route(
        intent=intent,
        available_agents=request.available_agents,
        available_tools=request.available_tools,
        context_size=request.context_size,
    )

    return RouteResponseSchema(
        agent=decision.agent,
        model=decision.model,
        tools=decision.tools,
        strategy=decision.strategy.value,
        complexity=decision.complexity,
        confidence=decision.confidence,
        reasoning=decision.reasoning,
        requires_approval=decision.requires_approval,
    )


@router.post("/plan", response_model=PlanResponseSchema)
async def create_plan(request: PlanRequestSchema):
    """Create adaptive execution plan."""
    from backend.app.intelligence.adaptive_planner import AdaptivePlanner
    from backend.app.intelligence.intent import TaskComplexity

    planner = AdaptivePlanner()
    plan = planner.create_plan(
        goal=request.goal,
        complexity=TaskComplexity(request.complexity),
        available_agents=request.available_agents,
        available_tools=request.available_tools,
    )

    return PlanResponseSchema(
        plan_id=plan.plan_id,
        steps=[
            PlanStepSchema(
                step_id=s.step_id,
                description=s.description,
                agent_type=s.agent_type,
                tools=s.tools,
                dependencies=s.dependencies,
                estimated_duration=s.estimated_duration,
                risk_level=s.risk_level,
            )
            for s in plan.steps
        ],
        complexity=plan.complexity.value,
        estimated_total_duration=plan.estimated_total_duration,
        quality_score=plan.quality_score,
    )


@router.post("/personalize", response_model=PersonalizationResponseSchema)
async def personalize_response(request: PersonalizationRequestSchema):
    """Personalize response content."""
    from backend.app.intelligence.personalization import ResponsePersonalizer
    personalizer = ResponsePersonalizer()

    result = personalizer.personalize(
        content=request.content,
        user_id=request.user_id,
        task_type=request.task_type,
        explicit_style=request.explicit_style,
    )

    return PersonalizationResponseSchema(
        content=result.content,
        style_applied=result.style_applied.value,
        adaptations=result.adaptations,
    )


@router.post("/safety-check", response_model=SafetyCheckResponseSchema)
async def safety_check(request: SafetyCheckRequestSchema):
    """Check content safety for memory/RAG."""
    from backend.app.intelligence.security import IntelligenceSecurityManager
    security = IntelligenceSecurityManager()

    if request.check_type == "memory":
        result = security.check_memory_safety(request.content, request.source)
    else:
        result = security.check_retrieval_safety(request.content)

    return SafetyCheckResponseSchema(
        allowed=result.allowed,
        reason=result.reason,
        risk_level=result.risk_level,
        detected_threats=result.detected_threats,
    )


@router.post("/feedback")
async def record_feedback(request: FeedbackRequestSchema):
    """Record user feedback for learning."""
    from backend.app.intelligence.user_profile import UserProfileManager
    manager = UserProfileManager()

    profile = manager.get_profile(request.user_id)

    if request.feedback_type == "positive":
        profile.set_preference("last_positive_feedback", True, confidence=0.9)
    elif request.feedback_type == "negative":
        profile.set_preference("last_negative_feedback", True, confidence=0.9)

    return {"status": "recorded", "user_id": request.user_id, "feedback_type": request.feedback_type}


@router.get("/stats", response_model=StatsResponseSchema)
async def get_intelligence_stats():
    """Get intelligence layer statistics."""
    from backend.app.intelligence.service import IntelligenceService
    service = IntelligenceService()
    return service.get_intelligence_stats()


@router.get("/dashboard", response_model=IntelligenceDashboardSchema)
async def get_intelligence_dashboard():
    """Get intelligence dashboard metrics."""
    from backend.app.intelligence.service import IntelligenceService
    service = IntelligenceService()
    stats = service.get_intelligence_stats()
    telemetry = stats.get("telemetry", {})

    return IntelligenceDashboardSchema(
        retrieval_quality=telemetry.get("retrieval", {}).get("success_rate", 0.0),
        task_success=telemetry.get("tasks", {}).get("success_rate", 0.0),
        verification_pass=telemetry.get("tasks", {}).get("verification_pass_rate", 0.0),
        average_context_tokens=telemetry.get("context", {}).get("average_tokens", 0),
        cache_hit_rate=telemetry.get("retrieval", {}).get("cache_hit_rate", 0.0),
        total_agents=len(stats.get("agent_performance", {})),
        total_tools=len(stats.get("tool_performance", {})),
        personalization_applied=telemetry.get("personalization_applied", 0),
    )


@router.post("/query-rewrite")
async def rewrite_query(query: str = Query(..., description="Query to rewrite")):
    """Rewrite query for better retrieval."""
    from backend.app.intelligence.query_rewriter import QueryRewriter
    rewriter = QueryRewriter()

    rewritten = rewriter.rewrite(query)
    multi = rewriter.generate_multi_queries(query, num_queries=3)

    return {
        "original": query,
        "rewritten": rewritten.rewritten,
        "query_type": rewritten.query_type,
        "multi_queries": [
            {"rewritten": mq.rewritten, "query_type": mq.query_type, "confidence": mq.confidence}
            for mq in multi
        ],
    }


@router.get("/cache/stats")
async def get_cache_stats():
    """Get retrieval cache statistics."""
    from backend.app.intelligence.cache import RetrievalCache
    cache = RetrievalCache()
    return cache.stats()

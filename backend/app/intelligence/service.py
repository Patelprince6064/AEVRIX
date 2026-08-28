"""Main intelligence service orchestrating all Phase 11 components."""
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from backend.app.intelligence.adaptive_planner import AdaptivePlanner, ExecutionPlan
from backend.app.intelligence.adaptive_router import AdaptiveRouter, RoutingDecision
from backend.app.intelligence.cache import RetrievalCache
from backend.app.intelligence.confidence import ConfidenceEngine, ConfidenceEstimate
from backend.app.intelligence.context_manager import (
    ContextResponse,
    IntelligenceContextManager,
)
from backend.app.intelligence.document_intelligence import DocumentIntelligenceEngine
from backend.app.intelligence.hybrid_rag import HybridRAGEngine, HybridRAGResult
from backend.app.intelligence.intent import IntentResult, TaskComplexity
from backend.app.intelligence.knowledge_graph import KnowledgeGraph
from backend.app.intelligence.memory_enhanced import (
    EnhancedMemory,
    EnhancedMemoryType,
    ImportanceScorer,
    MemoryConflictResolver,
    MemoryExpirationManager,
)
from backend.app.intelligence.performance_analytics import PerformanceAnalyzer, TaskOutcome
from backend.app.intelligence.personalization import ResponsePersonalizer
from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager
from backend.app.intelligence.query_rewriter import QueryRewriter
from backend.app.intelligence.security import IntelligenceSecurityManager
from backend.app.intelligence.telemetry import IntelligenceTelemetry
from backend.app.intelligence.user_profile import UserProfileManager

logger = logging.getLogger("nova.intelligence.service")


@dataclass
class IntelligenceServiceConfig:
    enabled: bool = True
    max_context_tokens: int = 12000
    max_memory_items: int = 50
    max_retrieval_results: int = 10
    rerank_top_k: int = 10
    memory_retention_days: int = 90
    temp_memory_retention_hours: int = 24
    knowledge_freshness_threshold_hours: float = 168.0
    cache_ttl: float = 300.0
    max_graph_depth: int = 4
    min_routing_sample_size: int = 5
    confidence_threshold: float = 0.55


class IntelligenceService:
    """Unified facade for all intelligence operations."""

    def __init__(self, config: Optional[IntelligenceServiceConfig] = None):
        self.config = config or IntelligenceServiceConfig()

        self.context_manager = IntelligenceContextManager()
        self.hybrid_rag = HybridRAGEngine()
        self.query_rewriter = QueryRewriter()
        self.knowledge_graph = KnowledgeGraph()
        self.document_intelligence = DocumentIntelligenceEngine()
        self.user_profile_manager = UserProfileManager()
        self.project_knowledge = ProjectKnowledgeManager()
        self.performance_analyzer = PerformanceAnalyzer()
        self.adaptive_router = AdaptiveRouter(self.performance_analyzer)
        self.adaptive_planner = AdaptivePlanner()
        self.confidence_engine = ConfidenceEngine()
        self.personalizer = ResponsePersonalizer(self.user_profile_manager)
        self.security = IntelligenceSecurityManager()
        self.cache = RetrievalCache(default_ttl=self.config.cache_ttl)
        self.telemetry = IntelligenceTelemetry()
        self.importance_scorer = ImportanceScorer()
        self.conflict_resolver = MemoryConflictResolver()
        self.expiration_manager = MemoryExpirationManager(self.config.temp_memory_retention_hours)

    async def process_query(
        self,
        user_id: str,
        query: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        system_instructions: str = "",
        retrieved_memories: Optional[str] = None,
        retrieved_knowledge: Optional[str] = None,
        task_history: Optional[str] = None,
        project_context: Optional[str] = None,
        user_preferences: Optional[str] = None,
    ) -> ContextResponse:
        if not self.config.enabled:
            return ContextResponse(
                intent=IntentResult(intent_type="unknown", confidence=0.0),
                entities=None,
                context_package=None,
                confidence=ConfidenceEstimate(overall_confidence=0.0, level="low"),
            )

        cached = self.cache.get(query, user_id, project_id)
        if cached:
            self.telemetry.record_retrieval(query, 0.0, len(cached) if isinstance(cached, list) else 1, cache_hit=True, user_id=user_id)
            return cached

        from backend.app.intelligence.context_manager import ContextRequest
        request = ContextRequest(
            user_id=user_id,
            user_message=query,
            project_id=project_id,
            conversation_id=conversation_id,
            conversation_history=conversation_history,
            system_instructions=system_instructions,
        )

        response = await self.context_manager.build_context(
            request=request,
            retrieved_memories=retrieved_memories,
            retrieved_knowledge=retrieved_knowledge,
            task_history=task_history,
            project_context=project_context,
            user_preferences=user_preferences,
        )

        self.telemetry.record_context_build(
            tokens=response.context_package.total_estimated_tokens,
            was_compressed=response.context_package.was_compressed,
            user_id=user_id,
        )

        self.cache.set(query, response, user_id, project_id, ttl=self.config.cache_ttl)

        return response

    def route_task(
        self,
        intent: IntentResult,
        available_agents: Optional[List[str]] = None,
        available_tools: Optional[List[str]] = None,
        context_size: int = 0,
    ) -> RoutingDecision:
        return self.adaptive_router.route(
            intent=intent,
            available_agents=available_agents,
            available_tools=available_tools,
            context_size=context_size,
        )

    def create_plan(
        self,
        goal: str,
        complexity: TaskComplexity,
        available_agents: Optional[List[str]] = None,
        available_tools: Optional[List[str]] = None,
    ) -> ExecutionPlan:
        return self.adaptive_planner.create_plan(
            goal=goal,
            complexity=complexity,
            available_agents=available_agents,
            available_tools=available_tools,
        )

    def record_task_outcome(
        self,
        task_id: str,
        task_type: str,
        agent_id: str,
        success: bool,
        duration: float,
        tool_name: Optional[str] = None,
        verification_score: float = 0.0,
        retry_count: int = 0,
        user_id: str = "",
    ) -> None:
        outcome = TaskOutcome(
            task_id=task_id,
            task_type=task_type,
            agent_id=agent_id,
            tool_name=tool_name,
            success=success,
            duration_seconds=duration,
            verification_score=verification_score,
            retry_count=retry_count,
        )
        self.performance_analyzer.record_outcome(outcome)
        self.telemetry.record_task_outcome(task_id, success, duration, user_id=user_id)

    def personalize_response(
        self,
        content: str,
        user_id: str,
        task_type: str = "general",
    ) -> str:
        result = self.personalizer.personalize(content, user_id, task_type)
        self.telemetry.record_personalization(user_id, result.style_applied.value)
        return result.content

    def check_memory_safety(self, content: str, source: str = "external") -> bool:
        result = self.security.check_memory_safety(content, source)
        return result.allowed

    def check_retrieval_safety(self, content: str) -> bool:
        result = self.security.check_retrieval_safety(content)
        return result.allowed

    def get_intelligence_stats(self) -> Dict[str, Any]:
        return {
            "telemetry": self.telemetry.get_summary(),
            "cache": self.cache.stats(),
            "knowledge_graph": {
                "entities": self.knowledge_graph.get_entity_count(),
                "relationships": self.knowledge_graph.get_relationship_count(),
            },
            "agent_performance": {
                agent_id: {
                    "task_count": perf.task_count,
                    "success_rate": perf.success_rate,
                    "average_duration": perf.average_duration,
                }
                for agent_id, perf in self.performance_analyzer.get_all_agent_performance().items()
            },
            "tool_performance": {
                tool_name: {
                    "call_count": perf.call_count,
                    "success_rate": perf.success_rate,
                    "average_latency_ms": perf.average_latency_ms,
                }
                for tool_name, perf in self.performance_analyzer.get_all_tool_performance().items()
            },
            "projects": self.project_knowledge.list_projects(),
        }

    def get_memory_health(self) -> Dict[str, Any]:
        return {
            "importance_scorer": "active",
            "conflict_resolver": "active",
            "expiration_manager": "active",
            "security_defense": "active",
        }

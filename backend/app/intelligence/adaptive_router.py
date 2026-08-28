"""Adaptive routing and model selection."""
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from backend.app.intelligence.intent import IntentResult, TaskComplexity
from backend.app.intelligence.performance_analytics import PerformanceAnalyzer

logger = logging.getLogger("nova.intelligence.adaptive_router")


class ExecutionStrategy(str, Enum):
    SINGLE_AGENT = "single_agent"
    MULTI_AGENT = "multi_agent"
    WORKFLOW = "workflow"
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"


@dataclass
class RoutingDecision:
    agent: str
    model: Optional[str] = None
    tools: List[str] = field(default_factory=list)
    strategy: ExecutionStrategy = ExecutionStrategy.SINGLE_AGENT
    complexity: str = "simple"
    confidence: float = 0.5
    reasoning: str = ""
    requires_approval: bool = False


class ModelRouter:
    """Routes tasks to appropriate models based on complexity and requirements."""

    MODEL_TIERS = {
        "efficient": {
            "max_context": 4096,
            "capabilities": ["simple_qa", "classification", "extraction"],
            "cost_factor": 0.3,
        },
        "balanced": {
            "max_context": 16384,
            "capabilities": ["code", "analysis", "writing", "simple_qa", "classification"],
            "cost_factor": 0.6,
        },
        "powerful": {
            "max_context": 128000,
            "capabilities": ["complex_reasoning", "code", "analysis", "writing", "planning", "multi_step"],
            "cost_factor": 1.0,
        },
    }

    def __init__(self, default_model: str = "balanced"):
        self.default_model = default_model
        self._model_costs: Dict[str, float] = {}

    def select_model(
        self,
        complexity: TaskComplexity,
        context_size: int = 0,
        requires_tools: bool = False,
        requires_reasoning: bool = False,
    ) -> str:
        if complexity in (TaskComplexity.SIMPLE,):
            tier = "efficient"
        elif complexity == TaskComplexity.MODERATE:
            tier = "balanced"
        else:
            tier = "powerful"

        if requires_reasoning and tier == "efficient":
            tier = "balanced"

        return tier

    def get_model_info(self, model_tier: str) -> Dict[str, Any]:
        return self.MODEL_TIERS.get(model_tier, self.MODEL_TIERS[self.default_model])


class AdaptiveRouter:
    """Main adaptive router combining agent selection, model selection, and strategy."""

    DEFAULT_AGENTS = {
        "general": {"capabilities": ["general"], "complexity_range": ["simple", "moderate"]},
        "research": {"capabilities": ["research", "analysis"], "complexity_range": ["moderate", "complex"]},
        "coding": {"capabilities": ["code", "debug"], "complexity_range": ["moderate", "complex", "multi_step"]},
        "writing": {"capabilities": ["writing", "documentation"], "complexity_range": ["moderate", "complex"]},
        "planning": {"capabilities": ["planning", "architecture"], "complexity_range": ["complex", "multi_step"]},
        "verification": {"capabilities": ["verification", "testing"], "complexity_range": ["moderate", "complex"]},
        "data_analysis": {"capabilities": ["data", "analysis"], "complexity_range": ["moderate", "complex"]},
        "file": {"capabilities": ["file", "documents"], "complexity_range": ["simple", "moderate"]},
        "browser": {"capabilities": ["web", "browser"], "complexity_range": ["simple", "moderate"]},
        "computer_use": {"capabilities": ["computer", "desktop"], "complexity_range": ["complex", "multi_step"]},
    }

    def __init__(
        self,
        performance_analyzer: Optional[PerformanceAnalyzer] = None,
        model_router: Optional[ModelRouter] = None,
    ):
        self.performance_analyzer = performance_analyzer or PerformanceAnalyzer()
        self.model_router = model_router or ModelRouter()

    def route(
        self,
        intent: IntentResult,
        available_agents: Optional[List[str]] = None,
        available_tools: Optional[List[str]] = None,
        context_size: int = 0,
        security_policy: Optional[Dict[str, Any]] = None,
    ) -> RoutingDecision:
        agents = available_agents or list(self.DEFAULT_AGENTS.keys())
        tools = available_tools or []

        agent_rec = self.performance_analyzer.recommend_agent(
            task_type=intent.intent_type if isinstance(intent.intent_type, str) else intent.intent_type.value,
            available_agents=agents,
        )

        best_agent = agent_rec.recommended_agent or "general"

        agent_info = self.DEFAULT_AGENTS.get(best_agent, {})
        if intent.task_complexity.value not in agent_info.get("complexity_range", ["simple"]):
            for agent_id, info in self.DEFAULT_AGENTS.items():
                if intent.task_complexity.value in info.get("complexity_range", []):
                    best_agent = agent_id
                    break

        model_tier = self.model_router.select_model(
            complexity=intent.task_complexity,
            context_size=context_size,
            requires_tools=intent.requires_tools,
        )

        strategy = self._determine_strategy(intent)

        requires_approval = intent.requires_human_approval
        if security_policy:
            if security_policy.get("require_approval_for_multi_agent") and strategy != ExecutionStrategy.SINGLE_AGENT:
                requires_approval = True
            if security_policy.get("high_risk_actions") and intent.task_complexity == TaskComplexity.LONG_RUNNING:
                requires_approval = True

        return RoutingDecision(
            agent=best_agent,
            model=model_tier,
            tools=tools,
            strategy=strategy,
            complexity=intent.task_complexity.value,
            confidence=agent_rec.confidence,
            reasoning=f"Agent: {best_agent} ({agent_rec.reasoning}); Model: {model_tier}; Strategy: {strategy.value}",
            requires_approval=requires_approval,
        )

    def _determine_strategy(self, intent: IntentResult) -> ExecutionStrategy:
        if intent.requires_multi_agent:
            if intent.task_complexity == TaskComplexity.MULTI_STEP:
                return ExecutionStrategy.MULTI_AGENT
            elif intent.task_complexity == TaskComplexity.LONG_RUNNING:
                return ExecutionStrategy.WORKFLOW
            return ExecutionStrategy.PARALLEL

        if intent.task_complexity in (TaskComplexity.COMPLEX, TaskComplexity.MULTI_STEP):
            return ExecutionStrategy.MULTI_AGENT

        return ExecutionStrategy.SINGLE_AGENT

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
    ) -> None:
        from backend.app.intelligence.performance_analytics import TaskOutcome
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

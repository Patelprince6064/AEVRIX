"""Agent and tool performance analytics."""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nova.intelligence.performance_analytics")


@dataclass
class TaskOutcome:
    task_id: str
    task_type: str
    agent_id: Optional[str] = None
    tool_name: Optional[str] = None
    status: str = "pending"
    duration_seconds: float = 0.0
    success: bool = False
    verification_score: float = 0.0
    retry_count: int = 0
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now(tz=timezone.utc).isoformat()


@dataclass
class AgentPerformance:
    agent_id: str
    task_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    success_rate: float = 0.0
    average_duration: float = 0.0
    average_verification_score: float = 0.0
    retry_rate: float = 0.0
    last_updated: str = ""

    def __post_init__(self):
        self.last_updated = datetime.now(tz=timezone.utc).isoformat()


@dataclass
class ToolPerformance:
    tool_name: str
    call_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    success_rate: float = 0.0
    average_latency_ms: float = 0.0
    timeout_count: int = 0
    last_updated: str = ""


@dataclass
class RoutingRecommendation:
    recommended_agent: str
    recommended_model: Optional[str] = None
    recommended_tools: List[str] = field(default_factory=list)
    confidence: float = 0.5
    reasoning: str = ""


class PerformanceAnalyzer:
    """Analyzes agent and tool performance for adaptive routing."""

    MIN_SAMPLE_SIZE = 5

    def __init__(self):
        self._outcomes: List[TaskOutcome] = []
        self._agent_performance: Dict[str, AgentPerformance] = {}
        self._tool_performance: Dict[str, ToolPerformance] = {}

    def record_outcome(self, outcome: TaskOutcome) -> None:
        self._outcomes.append(outcome)
        self._update_agent_stats(outcome)
        self._update_tool_stats(outcome)
        logger.debug(f"Recorded outcome: task={outcome.task_id}, success={outcome.success}")

    def _update_agent_stats(self, outcome: TaskOutcome) -> None:
        if not outcome.agent_id:
            return

        agent_id = outcome.agent_id
        if agent_id not in self._agent_performance:
            self._agent_performance[agent_id] = AgentPerformance(agent_id=agent_id)

        perf = self._agent_performance[agent_id]
        perf.task_count += 1

        if outcome.success:
            perf.success_count += 1
        else:
            perf.failure_count += 1

        perf.success_rate = perf.success_count / perf.task_count if perf.task_count > 0 else 0.0

        total_duration = perf.average_duration * (perf.task_count - 1) + outcome.duration_seconds
        perf.average_duration = total_duration / perf.task_count

        total_verification = perf.average_verification_score * (perf.task_count - 1) + outcome.verification_score
        perf.average_verification_score = total_verification / perf.task_count

        perf.retry_rate = sum(1 for o in self._outcomes if o.agent_id == agent_id and o.retry_count > 0) / perf.task_count
        perf.last_updated = datetime.now(tz=timezone.utc).isoformat()

    def _update_tool_stats(self, outcome: TaskOutcome) -> None:
        if not outcome.tool_name:
            return

        tool_name = outcome.tool_name
        if tool_name not in self._tool_performance:
            self._tool_performance[tool_name] = ToolPerformance(tool_name=tool_name)

        perf = self._tool_performance[tool_name]
        perf.call_count += 1

        if outcome.success:
            perf.success_count += 1
        else:
            perf.failure_count += 1

        perf.success_rate = perf.success_count / perf.call_count if perf.call_count > 0 else 0.0

        duration_ms = outcome.duration_seconds * 1000
        total_latency = perf.average_latency_ms * (perf.call_count - 1) + duration_ms
        perf.average_latency_ms = total_latency / perf.call_count

        if outcome.error_message and "timeout" in outcome.error_message.lower():
            perf.timeout_count += 1

        perf.last_updated = datetime.now(tz=timezone.utc).isoformat()

    def get_agent_performance(self, agent_id: str) -> Optional[AgentPerformance]:
        return self._agent_performance.get(agent_id)

    def get_tool_performance(self, tool_name: str) -> Optional[ToolPerformance]:
        return self._tool_performance.get(tool_name)

    def get_all_agent_performance(self) -> Dict[str, AgentPerformance]:
        return dict(self._agent_performance)

    def get_all_tool_performance(self) -> Dict[str, ToolPerformance]:
        return dict(self._tool_performance)

    def recommend_agent(
        self,
        task_type: str,
        available_agents: List[str],
    ) -> RoutingRecommendation:
        if not available_agents:
            return RoutingRecommendation(recommended_agent="general", confidence=0.3, reasoning="No agents available")

        scored_agents = []
        for agent_id in available_agents:
            perf = self._agent_performance.get(agent_id)
            if perf and perf.task_count >= self.MIN_SAMPLE_SIZE:
                score = perf.success_rate * 0.5 + perf.average_verification_score * 0.3 + (1.0 - perf.retry_rate) * 0.2
                scored_agents.append((agent_id, score, perf.task_count))

        if scored_agents:
            scored_agents.sort(key=lambda x: x[1], reverse=True)
            best = scored_agents[0]
            return RoutingRecommendation(
                recommended_agent=best[0],
                confidence=best[1],
                reasoning=f"Best performer: {best[0]} (success={best[1]:.2f}, samples={best[2]})",
            )

        return RoutingRecommendation(
            recommended_agent=available_agents[0],
            confidence=0.4,
            reasoning="No sufficient performance data, using default",
        )

    def recommend_tool(
        self,
        task_type: str,
        available_tools: List[str],
    ) -> RoutingRecommendation:
        if not available_tools:
            return RoutingRecommendation(recommended_tool=[], confidence=0.3)

        scored_tools = []
        for tool in available_tools:
            perf = self._tool_performance.get(tool)
            if perf and perf.call_count >= self.MIN_SAMPLE_SIZE:
                score = perf.success_rate * 0.5 + (1.0 - perf.average_latency_ms / 10000) * 0.3 + (1.0 - perf.timeout_count / max(perf.call_count, 1)) * 0.2
                scored_tools.append((tool, max(0, score)))

        scored_tools.sort(key=lambda x: x[1], reverse=True)
        recommended = [t[0] for t in scored_tools[:3]] if scored_tools else available_tools[:1]

        return RoutingRecommendation(
            recommended_agent="",
            recommended_tools=recommended,
            confidence=scored_tools[0][1] if scored_tools else 0.4,
            reasoning=f"Recommended tools: {recommended}",
        )

    def get_task_type_stats(self, task_type: str) -> Dict[str, Any]:
        type_outcomes = [o for o in self._outcomes if o.task_type == task_type]
        if not type_outcomes:
            return {"task_type": task_type, "count": 0}

        successes = sum(1 for o in type_outcomes if o.success)
        total_duration = sum(o.duration_seconds for o in type_outcomes)

        return {
            "task_type": task_type,
            "count": len(type_outcomes),
            "success_rate": successes / len(type_outcomes),
            "average_duration": total_duration / len(type_outcomes),
            "total_retries": sum(o.retry_count for o in type_outcomes),
        }

"""Adaptive planning and replanning based on execution signals."""
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from backend.app.intelligence.intent import TaskComplexity

logger = logging.getLogger("nova.intelligence.adaptive_planner")


@dataclass
class PlanStep:
    step_id: str
    description: str
    agent_type: str = "general"
    tools: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    estimated_duration: float = 0.0
    risk_level: str = "low"
    status: str = "pending"

    def __post_init__(self):
        if not self.step_id:
            self.step_id = f"step_{id(self)}"


@dataclass
class ExecutionPlan:
    plan_id: str
    steps: List[PlanStep]
    complexity: TaskComplexity = TaskComplexity.SIMPLE
    estimated_total_duration: float = 0.0
    estimated_cost: float = 0.0
    quality_score: float = 0.0
    risk_assessment: str = "low"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PlanQualityScore:
    completeness: float = 0.0
    dependency_correctness: float = 0.0
    tool_availability: float = 0.0
    risk: float = 0.0
    estimated_cost: float = 0.0
    estimated_duration: float = 0.0
    overall: float = 0.0


@dataclass
class WorkflowSignal:
    agent_type: str
    task_type: str
    success_rate: float
    average_duration: float
    common_failures: List[str] = field(default_factory=list)
    common_fixes: List[str] = field(default_factory=list)


class AdaptivePlanner:
    """Plans and replans tasks using historical execution signals."""

    def __init__(self):
        self._workflow_signals: Dict[str, List[WorkflowSignal]] = {}

    def create_plan(
        self,
        goal: str,
        complexity: TaskComplexity,
        available_agents: Optional[List[str]] = None,
        available_tools: Optional[List[str]] = None,
        historical_signals: Optional[List[WorkflowSignal]] = None,
    ) -> ExecutionPlan:
        agents = available_agents or ["general"]
        tools = available_tools or []

        steps = self._decompose_goal(goal, complexity, agents, tools)

        if historical_signals:
            steps = self._optimize_steps_with_signals(steps, historical_signals)

        plan = ExecutionPlan(
            plan_id=f"plan_{hash(goal) % 10000}",
            steps=steps,
            complexity=complexity,
            estimated_total_duration=sum(s.estimated_duration for s in steps),
        )

        quality = self.score_plan_quality(plan, available_agents, available_tools)
        plan.quality_score = quality.overall

        if quality.overall < 0.4:
            logger.warning(f"Low quality plan (score={quality.overall:.2f}), re-planning")
            steps = self._replan_for_quality(goal, complexity, agents, tools, quality)
            plan.steps = steps
            plan.quality_score = self.score_plan_quality(plan, available_agents, available_tools).overall

        return plan

    def _decompose_goal(
        self,
        goal: str,
        complexity: TaskComplexity,
        agents: List[str],
        tools: List[str],
    ) -> List[PlanStep]:
        steps = []

        if complexity == TaskComplexity.SIMPLE:
            steps.append(PlanStep(
                step_id="s1",
                description=goal,
                agent_type="general",
                estimated_duration=30.0,
            ))
        elif complexity == TaskComplexity.MODERATE:
            steps.append(PlanStep(
                step_id="s1",
                description="Analyze requirements",
                agent_type="general",
                estimated_duration=20.0,
            ))
            steps.append(PlanStep(
                step_id="s2",
                description="Execute main task",
                agent_type=self._pick_agent("task", agents),
                dependencies=["s1"],
                estimated_duration=60.0,
            ))
            steps.append(PlanStep(
                step_id="s3",
                description="Verify result",
                agent_type="verification",
                dependencies=["s2"],
                estimated_duration=20.0,
            ))
        elif complexity == TaskComplexity.COMPLEX:
            steps.append(PlanStep(
                step_id="s1",
                description="Research and gather context",
                agent_type="research",
                estimated_duration=30.0,
            ))
            steps.append(PlanStep(
                step_id="s2",
                description="Plan implementation",
                agent_type="planning",
                dependencies=["s1"],
                estimated_duration=20.0,
            ))
            steps.append(PlanStep(
                step_id="s3",
                description="Execute implementation",
                agent_type=self._pick_agent("implementation", agents),
                dependencies=["s2"],
                estimated_duration=120.0,
            ))
            steps.append(PlanStep(
                step_id="s4",
                description="Verify and test",
                agent_type="verification",
                dependencies=["s3"],
                estimated_duration=40.0,
            ))
        elif complexity == TaskComplexity.MULTI_STEP:
            steps.append(PlanStep(
                step_id="s1",
                description="Research phase",
                agent_type="research",
                estimated_duration=40.0,
            ))
            steps.append(PlanStep(
                step_id="s2",
                description="Initial verification",
                agent_type="verification",
                dependencies=["s1"],
                estimated_duration=20.0,
            ))
            steps.append(PlanStep(
                step_id="s3",
                description="Implementation phase",
                agent_type=self._pick_agent("implementation", agents),
                dependencies=["s2"],
                estimated_duration=120.0,
            ))
            steps.append(PlanStep(
                step_id="s4",
                description="Documentation",
                agent_type="writing",
                dependencies=["s3"],
                estimated_duration=30.0,
            ))
            steps.append(PlanStep(
                step_id="s5",
                description="Final verification",
                agent_type="verification",
                dependencies=["s3"],
                estimated_duration=40.0,
            ))
        else:
            steps.append(PlanStep(
                step_id="s1",
                description=goal,
                agent_type="general",
                estimated_duration=300.0,
            ))

        return steps

    def _pick_agent(self, role: str, available_agents: List[str]) -> str:
        role_map = {
            "task": ["coding", "general"],
            "implementation": ["coding", "general"],
            "research": ["research", "general"],
            "writing": ["writing", "general"],
        }
        candidates = role_map.get(role, ["general"])
        for c in candidates:
            if c in available_agents:
                return c
        return available_agents[0] if available_agents else "general"

    def _optimize_steps_with_signals(
        self,
        steps: List[PlanStep],
        signals: List[WorkflowSignal],
    ) -> List[PlanStep]:
        signal_map = {s.agent_type: s for s in signals}

        for step in steps:
            signal = signal_map.get(step.agent_type)
            if signal:
                if signal.success_rate < 0.5:
                    step.risk_level = "high"
                    logger.info(f"Marking step {step.step_id} as high risk (success_rate={signal.success_rate:.2f})")
                if signal.common_failures:
                    step.metadata = {"common_failures": signal.common_failures}

        return steps

    def score_plan_quality(
        self,
        plan: ExecutionPlan,
        available_agents: Optional[List[str]] = None,
        available_tools: Optional[List[str]] = None,
    ) -> PlanQualityScore:
        agents = available_agents or ["general"]
        tools = available_tools or []

        completeness = len(plan.steps) / max(1, len(plan.steps))

        dep_errors = 0
        step_ids = {s.step_id for s in plan.steps}
        for step in plan.steps:
            for dep in step.dependencies:
                if dep not in step_ids:
                    dep_errors += 1
        dep_correctness = max(0, 1.0 - dep_errors * 0.2)

        tool_coverage = 0
        total_tools_needed = 0
        for step in plan.steps:
            total_tools_needed += len(step.tools)
            for t in step.tools:
                if t in tools:
                    tool_coverage += 1
        tool_score = tool_coverage / max(1, total_tools_needed) if total_tools_needed > 0 else 1.0

        high_risk_count = sum(1 for s in plan.steps if s.risk_level == "high")
        risk_score = max(0, 1.0 - high_risk_count * 0.15)

        overall = (completeness * 0.2 + dep_correctness * 0.25 + tool_score * 0.2 + risk_score * 0.35)

        return PlanQualityScore(
            completeness=completeness,
            dependency_correctness=dep_correctness,
            tool_availability=tool_score,
            risk=risk_score,
            overall=overall,
        )

    def _replan_for_quality(
        self,
        goal: str,
        complexity: TaskComplexity,
        agents: List[str],
        tools: List[str],
        current_quality: PlanQualityScore,
    ) -> List[PlanStep]:
        if current_quality.dependency_correctness < 0.8:
            return self._decompose_goal(goal, TaskComplexity.SIMPLE, agents, tools)
        return self._decompose_goal(goal, complexity, agents, tools)

    def replan_after_failure(
        self,
        plan: ExecutionPlan,
        failed_step_id: str,
        error: str,
        completed_steps: List[str],
    ) -> ExecutionPlan:
        new_steps = []
        for step in plan.steps:
            if step.step_id in completed_steps:
                new_steps.append(step)
            elif step.step_id == failed_step_id:
                retry_step = PlanStep(
                    step_id=f"{step.step_id}_retry",
                    description=f"Retry: {step.description}",
                    agent_type=step.agent_type,
                    tools=step.tools,
                    dependencies=list(step.dependencies),
                    estimated_duration=step.estimated_duration * 1.5,
                    risk_level="high",
                )
                new_steps.append(retry_step)
            else:
                remaining_deps = [d for d in step.dependencies if d not in completed_steps and d != failed_step_id]
                if not remaining_deps:
                    new_steps.append(step)

        return ExecutionPlan(
            plan_id=f"{plan.plan_id}_replan",
            steps=new_steps,
            complexity=plan.complexity,
            estimated_total_duration=sum(s.estimated_duration for s in new_steps),
        )

    def record_workflow_signal(self, signal: WorkflowSignal) -> None:
        key = signal.agent_type
        if key not in self._workflow_signals:
            self._workflow_signals[key] = []
        self._workflow_signals[key].append(signal)
        if len(self._workflow_signals[key]) > 100:
            self._workflow_signals[key] = self._workflow_signals[key][-100:]

    def get_signals_for_agent(self, agent_type: str) -> List[WorkflowSignal]:
        return self._workflow_signals.get(agent_type, [])

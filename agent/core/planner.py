"""Structured task planner and dynamic replanning for AEVRIX Agent."""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from agent.core.observation import Observation, ObservationType
from agent.core.task import TaskStatus

logger = logging.getLogger("nova.planner")


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


class StepStatus(str, Enum):
    """Lifecycle statuses for individual plan steps."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class PlanStep:
    """A single discrete step within an agent execution plan."""
    id: int
    description: str
    status: StepStatus = StepStatus.PENDING
    tool_name: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=utc_now)
    completed_at: Optional[datetime] = None

    def mark_in_progress(self) -> None:
        self.status = StepStatus.IN_PROGRESS

    def mark_completed(self, result: Any = None) -> None:
        self.status = StepStatus.COMPLETED
        self.result = result
        self.completed_at = utc_now()
        
    def mark_failed(self, error: str) -> None:
        self.status = StepStatus.FAILED
        self.error = error
        self.completed_at = utc_now()

    def mark_skipped(self, reason: Optional[str] = None) -> None:
        self.status = StepStatus.SKIPPED
        self.error = reason
        self.completed_at = utc_now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "status": self.status.value if isinstance(self.status, StepStatus) else str(self.status),
            "tool_name": self.tool_name,
            "result": self.result,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlanStep":
        status_val = data.get("status", StepStatus.PENDING)
        status = (
            StepStatus(status_val)
            if status_val in [s.value for s in StepStatus]
            else StepStatus.PENDING
        )
        created_at = (
            datetime.fromisoformat(data["created_at"])
            if data.get("created_at")
            else utc_now()
        )
        completed_at = (
            datetime.fromisoformat(data["completed_at"])
            if data.get("completed_at")
            else None
        )
        return cls(
            id=data.get("id", 1),
            description=data.get("description", ""),
            status=status,
            tool_name=data.get("tool_name"),
            result=data.get("result"),
            error=data.get("error"),
            created_at=created_at,
            completed_at=completed_at,
        )


@dataclass
class Plan:
    """Structured execution plan composed of ordered steps."""
    goal: str
    steps: List[PlanStep] = field(default_factory=list)
    is_complex: bool = False
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def get_current_step(self) -> Optional[PlanStep]:
        """Return the first in-progress or pending step."""
        for step in self.steps:
            if step.status in (StepStatus.IN_PROGRESS, StepStatus.PENDING):
                return step
        return None

    def get_step_by_id(self, step_id: int) -> Optional[PlanStep]:
        for step in self.steps:
            if step.id == step_id:
                return step
        return None

    def mark_step_completed(self, step_id: int, result: Any = None) -> None:
        step = self.get_step_by_id(step_id)
        if step:
            step.mark_completed(result)
            self.updated_at = utc_now()

    def mark_step_failed(self, step_id: int, error: str) -> None:
        step = self.get_step_by_id(step_id)
        if step:
            step.mark_failed(error)
            self.updated_at = utc_now()

    def add_step(self, description: str, tool_name: Optional[str] = None, insert_after_id: Optional[int] = None) -> PlanStep:
        next_id = max([s.id for s in self.steps], default=0) + 1
        new_step = PlanStep(id=next_id, description=description, tool_name=tool_name)
        if insert_after_id is not None:
            idx = next((i for i, s in enumerate(self.steps) if s.id == insert_after_id), len(self.steps) - 1)
            self.steps.insert(idx + 1, new_step)
        else:
            self.steps.append(new_step)
        self.updated_at = utc_now()
        return new_step

    def is_all_completed(self) -> bool:
        if not self.steps:
            return True
        return all(s.status in (StepStatus.COMPLETED, StepStatus.SKIPPED) for s in self.steps)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal": self.goal,
            "is_complex": self.is_complex,
            "steps": [s.to_dict() for s in self.steps],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Plan":
        created_at = (
            datetime.fromisoformat(data["created_at"])
            if data.get("created_at")
            else utc_now()
        )
        updated_at = (
            datetime.fromisoformat(data["updated_at"])
            if data.get("updated_at")
            else utc_now()
        )
        steps_data = data.get("steps", [])
        steps = [PlanStep.from_dict(s) for s in steps_data]
        return cls(
            goal=data.get("goal", ""),
            is_complex=data.get("is_complex", False),
            steps=steps,
            created_at=created_at,
            updated_at=updated_at,
        )


class Planner:
    """Planner analyzing goals, generating structured plans, and supporting dynamic replanning."""

    def should_plan(self, goal: str) -> bool:
        """Lightweight assessment: determine if a request requires multi-step planning."""
        text = goal.lower().strip()

        # Simple conversational queries or single math operations do NOT need multi-step planning
        simple_patterns = [
            "hello", "hi", "hey", "thanks", "thank you", "who are you",
            "what is your name", "help",
        ]
        if text in simple_patterns or len(text) < 12:
            return False

        # Multi-operation indicators: "and", "then", "compare", "which is larger", "difference", "if ... then"
        complex_indicators = [
            " and ", " then ", "after that", "compare", "which is larger",
            "which is greater", "difference between", "larger", "smaller",
            "if ", "first", "second", "multiple", "steps", "find and",
            "research", "latest", "find three", "compare three", "read this webpage",
            "summarize this page",
        ]
        has_complex_keyword = any(ind in text for ind in complex_indicators)

        # Count operator, calculation, or web occurrences
        calc_keywords = [
            "calculate", "compute", "+", "-", "*", "/", "sqrt", "time in", "analyze",
            "search", "web", "http://", "https://", "price", "pricing", "framework", "python 3.13"
        ]
        keyword_hits = sum(1 for kw in calc_keywords if kw in text)

        return has_complex_keyword or keyword_hits >= 2

    def create_direct_plan(self, goal: str) -> Plan:
        """Create a single-step direct plan for simple requests."""
        return Plan(
            goal=goal,
            is_complex=False,
            steps=[
                PlanStep(id=1, description=f"Respond to: {goal[:50]}", status=StepStatus.PENDING)
            ],
        )

    def create_plan(self, goal: str) -> Plan:
        """Generate structured plan for a user goal."""
        text = goal.lower()

        # Phase 5: Tabular Data Analysis & Python/Pandas chart generation (e.g. "Analyze sales.csv", "Plot monthly revenue")
        if any(ext in text for ext in [".csv", ".xlsx", ".tsv", "dataset", "dataframe", "sales.csv"]) or (
            ("analyze" in text or "chart" in text or "plot" in text or "revenue" in text) and ("file" in text or "data" in text or "csv" in text)
        ):
            steps = [
                PlanStep(id=1, description="Inspect dataset schema, columns, and structure", tool_name="file_info"),
                PlanStep(id=2, description="Run sandboxed Python analysis to calculate statistics and aggregations", tool_name="python_analyze"),
                PlanStep(id=3, description="Extract findings and generated chart artifacts"),
                PlanStep(id=4, description="Formulate comprehensive analytical explanation with metrics"),
            ]
            return Plan(goal=goal, is_complex=True, steps=steps)

        # Phase 5: Document Reading & Extraction (e.g. "Read report.pdf and summarize", "Read docx")
        if any(ext in text for ext in [".pdf", ".docx", ".txt", ".md", ".json"]) and ("read" in text or "summarize" in text or "search" in text or "what" in text):
            steps = [
                PlanStep(id=1, description="Inspect document metadata and structure", tool_name="file_info"),
                PlanStep(id=2, description="Read and extract relevant document content chunks", tool_name="file_read"),
                PlanStep(id=3, description="Synthesize findings and cite document pages or sections"),
            ]
            return Plan(goal=goal, is_complex=True, steps=steps)

        # Web Research / Multi-Source comparison (e.g., "compare three AI agent frameworks", "find three python courses")
        if ("compare" in text or "research" in text or "find" in text or "latest" in text) and (
            "agent" in text or "framework" in text or "course" in text or "pricing" in text or "price" in text or "python" in text or "web" in text
        ):
            steps = [
                PlanStep(id=1, description="Search the web for authoritative sources and documentation", tool_name="web_search"),
                PlanStep(id=2, description="Open and read primary source content", tool_name="open_url"),
                PlanStep(id=3, description="Extract and compare specifications, pricing, and key findings"),
                PlanStep(id=4, description="Synthesize comprehensive report with source citations"),
            ]
            return Plan(goal=goal, is_complex=True, steps=steps)

        # Webpage Reading / URL analysis (e.g. "Read this webpage and summarize it: https://...")
        if "http://" in text or "https://" in text or "read this webpage" in text or "summarize" in text:
            steps = [
                PlanStep(id=1, description="Validate URL and open public webpage", tool_name="open_url"),
                PlanStep(id=2, description="Extract and clean text content from webpage", tool_name="extract_page"),
                PlanStep(id=3, description="Synthesize clean summary and cite source URL"),
            ]
            return Plan(goal=goal, is_complex=True, steps=steps)

        # Check if it's a comparison / multi-calc request (e.g. 120 * 15 and 500 / 4)
        if ("calculate" in text or "compute" in text or "*" in text or "/" in text) and (
            "compare" in text or "larger" in text or "greater" in text or "difference" in text or " and " in text
        ):
            steps = [
                PlanStep(id=1, description="Calculate initial mathematical operation(s)", tool_name="calculator"),
                PlanStep(id=2, description="Calculate secondary mathematical operation(s)", tool_name="calculator"),
                PlanStep(id=3, description="Compare results and evaluate condition"),
                PlanStep(id=4, description="Formulate final recommendation and response"),
            ]
            return Plan(goal=goal, is_complex=True, steps=steps)

        # Multi-step information / analysis request
        if "analyze" in text or "compare" in text:
            steps = [
                PlanStep(id=1, description="Gather data and analyze input parameters"),
                PlanStep(id=2, description="Process analytics and metrics"),
                PlanStep(id=3, description="Synthesize findings into final summary"),
            ]
            return Plan(goal=goal, is_complex=True, steps=steps)

        # Fallback multi-step
        steps = [
            PlanStep(id=1, description="Execute required operations and tool actions"),
            PlanStep(id=2, description="Process observations and formulate final answer"),
        ]
        return Plan(goal=goal, is_complex=True, steps=steps)


    def replan(self, plan: Plan, latest_observation: Optional[Observation], reason: str = "") -> Plan:
        """Dynamically adapt an existing plan in response to failures or new observations."""
        logger.info(f"Dynamically replanning: {reason}")
        current_step = plan.get_current_step()

        if latest_observation and not latest_observation.success:
            # Tool failure: insert retry step or alternative
            if current_step:
                current_step.mark_failed(latest_observation.error or "Tool execution failure")
                # Add retry step
                retry_step = plan.add_step(
                    description=f"Retry operation with adjusted arguments: {current_step.description}",
                    tool_name=current_step.tool_name,
                    insert_after_id=current_step.id,
                )
                logger.info(f"Added retry step #{retry_step.id} to plan")
        else:
            if current_step and current_step.status == StepStatus.PENDING:
                current_step.mark_in_progress()

        plan.updated_at = utc_now()
        return plan

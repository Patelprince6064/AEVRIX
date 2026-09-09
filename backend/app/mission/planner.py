"""Mission planner - converts objectives into structured task plans."""
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.app.core.config import get_settings
from backend.app.mission.models import MissionPlan, MissionStatus

logger = logging.getLogger("nova.mission.planner")
settings = get_settings()


class MissionPlanner:
    """Converts high-level objectives into structured mission plans."""

    async def create_plan(
        self,
        objective: str,
        description: str = "",
        available_agents: Optional[List[str]] = None,
        available_skills: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> MissionPlan:
        tasks = self._generate_plan_from_objective(
            objective, description, available_agents, available_skills, context
        )
        return MissionPlan(tasks=tasks, version=1)

    def _generate_plan_from_objective(
        self,
        objective: str,
        description: str = "",
        available_agents: Optional[List[str]] = None,
        available_skills: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        objective_lower = objective.lower()
        tasks: List[Dict[str, Any]] = []

        if any(kw in objective_lower for kw in ["research", "investigate", "find", "search"]):
            tasks.append({
                "id": str(uuid.uuid4()),
                "step_number": len(tasks) + 1,
                "title": "Research and gather information",
                "description": f"Research: {objective}",
                "status": "pending",
                "assigned_agent": "research",
                "dependencies": [],
                "required_tools": ["web_search", "browser"],
                "verification": {"type": "content_exists", "min_length": 100},
            })

        if any(kw in objective_lower for kw in ["analyze", "compare", "evaluate", "assess"]):
            deps = [tasks[-1]["id"]] if tasks else []
            tasks.append({
                "id": str(uuid.uuid4()),
                "step_number": len(tasks) + 1,
                "title": "Analyze gathered information",
                "description": f"Analyze results for: {objective}",
                "status": "pending",
                "assigned_agent": "data",
                "dependencies": deps,
                "required_tools": ["python"],
                "verification": {"type": "content_exists", "min_length": 50},
            })

        if any(kw in objective_lower for kw in ["write", "draft", "create text", "summarize"]):
            deps = [tasks[-1]["id"]] if tasks else []
            tasks.append({
                "id": str(uuid.uuid4()),
                "step_number": len(tasks) + 1,
                "title": "Write and draft content",
                "description": f"Write content for: {objective}",
                "status": "pending",
                "assigned_agent": "writing",
                "dependencies": deps,
                "required_tools": [],
                "verification": {"type": "content_exists", "min_length": 200},
            })

        if any(kw in objective_lower for kw in ["report", "pdf", "document", "presentation", "xlsx", "docx", "pptx"]):
            deps = [tasks[-1]["id"]] if tasks else []
            tasks.append({
                "id": str(uuid.uuid4()),
                "step_number": len(tasks) + 1,
                "title": "Generate final artifact",
                "description": f"Generate output for: {objective}",
                "status": "pending",
                "assigned_agent": "document",
                "dependencies": deps,
                "required_tools": ["artifact_generation"],
                "verification": {"type": "artifact_valid"},
            })

        if any(kw in objective_lower for kw in ["code", "program", "implement", "build", "develop"]):
            tasks.append({
                "id": str(uuid.uuid4()),
                "step_number": len(tasks) + 1,
                "title": "Implement solution",
                "description": f"Code implementation for: {objective}",
                "status": "pending",
                "assigned_agent": "coding",
                "dependencies": [],
                "required_tools": ["python_execute"],
                "verification": {"type": "code_executes"},
            })

        if not tasks:
            tasks.append({
                "id": str(uuid.uuid4()),
                "step_number": 1,
                "title": "Execute objective",
                "description": objective,
                "status": "pending",
                "assigned_agent": "general",
                "dependencies": [],
                "required_tools": [],
                "verification": {"type": "content_exists", "min_length": 50},
            })

        tasks.append({
            "id": str(uuid.uuid4()),
            "step_number": len(tasks) + 1,
            "title": "Verify and finalize",
            "description": "Verify all outputs and confirm objective completion",
            "status": "pending",
            "assigned_agent": "verification",
            "dependencies": [t["id"] for t in tasks],
            "required_tools": [],
            "verification": {"type": "objective_satisfied"},
        })

        return tasks

    async def replan(
        self,
        mission_id: str,
        objective: str,
        completed_tasks: List[Dict[str, Any]],
        failed_task: Optional[Dict[str, Any]] = None,
        plan_version: int = 1,
        context: Optional[Dict[str, Any]] = None,
    ) -> MissionPlan:
        completed_ids = {t["id"] for t in completed_tasks}
        remaining_objective = objective

        new_tasks: List[Dict[str, Any]] = []
        if failed_task:
            alt = dict(failed_task)
            alt["id"] = str(uuid.uuid4())
            alt["step_number"] = len(completed_tasks) + 1
            alt["status"] = "pending"
            alt["retry_count"] = 0
            alt["dependencies"] = [t["id"] for t in completed_tasks]
            alt["metadata"] = {"replan_reason": "previous_failure", "original_task": failed_task.get("id")}
            new_tasks.append(alt)

        new_tasks.append({
            "id": str(uuid.uuid4()),
            "step_number": len(completed_tasks) + len(new_tasks) + 1,
            "title": "Verify and finalize",
            "description": "Verify all outputs and confirm objective completion",
            "status": "pending",
            "assigned_agent": "verification",
            "dependencies": [t["id"] for t in new_tasks] if new_tasks else list(completed_ids),
            "required_tools": [],
            "verification": {"type": "objective_satisfied"},
        })

        return MissionPlan(tasks=new_tasks, version=plan_version + 1)

"""WorkflowManager - high-level API for workflow operations."""
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

from backend.app.workflows.engine import WorkflowEngine
from backend.app.workflows.definition import WorkflowDefinition, TriggerConfig, TriggerType
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


_workflow_engine: Optional[WorkflowEngine] = None


def get_workflow_engine() -> WorkflowEngine:
    global _workflow_engine
    if _workflow_engine is None:
        _workflow_engine = WorkflowEngine()
    return _workflow_engine


class WorkflowManager:
    """High-level workflow management facade."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.engine = get_workflow_engine()

    async def start(self):
        await self.engine.start()

    async def stop(self):
        await self.engine.stop()

    async def create_workflow_from_natural_language(self, description: str, user_id: str, timezone_str: str = "UTC") -> WorkflowDefinition:
        """Convert natural language description to a structured workflow."""
        # Simple keyword-based workflow planning
        steps = []
        trigger = TriggerConfig(type=TriggerType.MANUAL)
        
        desc_lower = description.lower()
        
        # Detect trigger type
        if any(word in desc_lower for word in ["every day", "daily", "every morning", "each day"]):
            trigger = TriggerConfig(type=TriggerType.SCHEDULE, schedule_frequency="daily", schedule_time="08:00", timezone=timezone_str)
        elif any(word in desc_lower for word in ["every week", "weekly", "every monday", "every friday"]):
            day = "monday"
            if "monday" in desc_lower: day = "monday"
            elif "tuesday" in desc_lower: day = "tuesday"
            elif "wednesday" in desc_lower: day = "wednesday"
            elif "thursday" in desc_lower: day = "thursday"
            elif "friday" in desc_lower: day = "friday"
            elif "saturday" in desc_lower: day = "saturday"
            elif "sunday" in desc_lower: day = "sunday"
            trigger = TriggerConfig(type=TriggerType.SCHEDULE, schedule_frequency="weekly", schedule_day=day, schedule_time="08:00", timezone=timezone_str)
        elif any(word in desc_lower for word in ["every month", "monthly"]):
            trigger = TriggerConfig(type=TriggerType.SCHEDULE, schedule_frequency="monthly", schedule_time="08:00", timezone=timezone_str)
        elif any(word in desc_lower for word in ["every hour", "hourly"]):
            trigger = TriggerConfig(type=TriggerType.SCHEDULE, schedule_frequency="hourly", timezone=timezone_str)
        elif "when" in desc_lower or "if" in desc_lower or "monitor" in desc_lower:
            trigger = TriggerConfig(type=TriggerType.CONDITION)
        
        # Detect steps based on keywords
        if any(word in desc_lower for word in ["search", "research", "find", "look up", "check news", "ai news"]):
            steps.append({"agent_type": "research", "task_description": "Search and gather information"})
        if any(word in desc_lower for word in ["analyze", "analyse", "data"]):
            steps.append({"agent_type": "data_analysis", "task_description": "Analyze collected data"})
        if any(word in desc_lower for word in ["summarize", "summary", "summarise", "report", "write"]):
            steps.append({"agent_type": "writing", "task_description": "Create summary report"})
        if any(word in desc_lower for word in ["verify", "check", "validate", "confirm"]):
            steps.append({"agent_type": "verification", "task_description": "Verify findings and claims"})
        if any(word in desc_lower for word in ["notify", "send", "alert", "tell me"]):
            steps.append({"agent_type": "general", "task_description": "Send notification with results"})
        
        # Default fallback
        if not steps:
            steps = [{"agent_type": "research", "task_description": description}]
        
        workflow_steps = []
        for i, step in enumerate(steps):
            workflow_steps.append({
                "step_id": f"step_{i+1}",
                "agent_type": step["agent_type"],
                "task_description": step["task_description"],
            })
        
        definition = WorkflowDefinition(
            id=str(uuid.uuid4()),
            name=description[:100] if len(description) > 100 else description,
            description=description,
            trigger=trigger,
            steps=workflow_steps,
        )
        
        return definition

    async def get_dashboard_stats(self, user_id: str) -> Dict[str, Any]:
        """Get workflow dashboard statistics."""
        workflows = await self.engine.list_workflows(user_id)
        
        active = sum(1 for w in workflows if w.status.value == "active")
        paused = sum(1 for w in workflows if w.status.value == "paused")
        failed = sum(1 for w in workflows if w.status.value == "failed")
        
        return {
            "total_workflows": len(workflows),
            "active_workflows": active,
            "paused_workflows": paused,
            "failed_workflows": failed,
        }

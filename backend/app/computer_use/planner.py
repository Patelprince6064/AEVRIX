"""Computer-use task planner — decomposes goals into ordered UI actions."""
from typing import Any, Dict, List, Optional
from backend.app.computer_use.state import ActionType, ComputerAction, RiskLevel
from backend.app.computer_use.safety import SafetyManager
from backend.app.core.logging import logger


class ComputerUsePlan:
    """A plan of computer-use actions to accomplish a goal."""

    def __init__(self, goal: str, session_id: str):
        self.goal = goal
        self.session_id = session_id
        self.steps: List[Dict[str, Any]] = []
        self.current_step_index = 0
        self.status = "created"

    def add_step(self, action_type: str, target: str = "", parameters: Optional[Dict] = None,
                 description: str = "", expected_outcome: str = "") -> int:
        step = {
            "index": len(self.steps),
            "action_type": action_type,
            "target": target,
            "parameters": parameters or {},
            "description": description,
            "expected_outcome": expected_outcome,
            "status": "pending",
        }
        self.steps.append(step)
        return step["index"]

    def get_current_step(self) -> Optional[Dict]:
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None

    def advance(self) -> bool:
        if self.current_step_index < len(self.steps) - 1:
            self.current_step_index += 1
            return True
        return False

    def mark_step_completed(self, index: int, result: Optional[Dict] = None) -> None:
        if 0 <= index < len(self.steps):
            self.steps[index]["status"] = "completed"
            self.steps[index]["result"] = result

    def mark_step_failed(self, index: int, error: str = "") -> None:
        if 0 <= index < len(self.steps):
            self.steps[index]["status"] = "failed"
            self.steps[index]["error"] = error

    def to_action(self, step: Dict[str, Any]) -> ComputerAction:
        return ComputerAction(
            action_type=step["action_type"],
            target=step.get("target", ""),
            parameters=step.get("parameters", {}),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal": self.goal,
            "session_id": self.session_id,
            "steps": self.steps,
            "current_step_index": self.current_step_index,
            "status": self.status,
            "total_steps": len(self.steps),
        }


class ComputerUsePlanner:
    """Plans computer-use action sequences for user goals."""

    def __init__(self, safety: Optional[SafetyManager] = None):
        self.safety = safety or SafetyManager()

    def create_plan(self, goal: str, session_id: str,
                    context: Optional[Dict] = None) -> ComputerUsePlan:
        plan = ComputerUsePlan(goal=goal, session_id=session_id)
        goal_lower = goal.lower()
        if any(kw in goal_lower for kw in ["open", "navigate", "go to", "visit"]):
            url = self._extract_url(goal, context)
            plan.add_step(
                action_type=ActionType.NAVIGATE.value,
                target=url,
                parameters={"url": url},
                description=f"Navigate to {url}",
                expected_outcome=f"Page loads at {url}",
            )
        if any(kw in goal_lower for kw in ["search", "find", "look for"]):
            query = self._extract_search_query(goal, context)
            plan.add_step(
                action_type=ActionType.TYPE.value,
                target="search box",
                parameters={"text": query},
                description=f"Type search query: {query}",
                expected_outcome="Search results appear",
            )
        if any(kw in goal_lower for kw in ["click", "press", "select"]):
            target = self._extract_click_target(goal, context)
            plan.add_step(
                action_type=ActionType.CLICK.value,
                target=target,
                description=f"Click '{target}'",
                expected_outcome=f"Action triggered for '{target}'",
            )
        if any(kw in goal_lower for kw in ["fill", "enter", "type", "input"]):
            field_info = self._extract_form_info(goal, context)
            plan.add_step(
                action_type=ActionType.TYPE.value,
                target=field_info.get("field", ""),
                parameters={"text": field_info.get("value", "")},
                description=f"Fill in '{field_info.get('field', '')}' with '{field_info.get('value', '')}'",
                expected_outcome="Field is populated",
            )
        if any(kw in goal_lower for kw in ["submit", "send", "confirm"]):
            plan.add_step(
                action_type=ActionType.CLICK.value,
                target="submit button",
                description="Click submit button",
                expected_outcome="Form is submitted",
            )
        if any(kw in goal_lower for kw in ["read", "scroll", "get", "extract", "check"]):
            plan.add_step(
                action_type=ActionType.SCREENSHOT.value,
                description="Take screenshot for observation",
                expected_outcome="Page state captured",
            )
            plan.add_step(
                action_type=ActionType.SCROLL.value,
                parameters={"direction": "down", "amount": 500},
                description="Scroll down to read more",
                expected_outcome="More content visible",
            )
        if not plan.steps:
            plan.add_step(
                action_type=ActionType.SCREENSHOT.value,
                description="Observe current page state",
                expected_outcome="Page state captured",
            )
        plan.status = "ready"
        return plan

    def replan(self, plan: ComputerUsePlan, failed_step_index: int,
               error: str) -> ComputerUsePlan:
        if failed_step_index < len(plan.steps):
            plan.steps[failed_step_index]["status"] = "retry_planned"
        return plan

    def _extract_url(self, goal: str, context: Optional[Dict] = None) -> str:
        import re
        url_match = re.search(r'https?://[^\s]+', goal)
        if url_match:
            return url_match.group(0)
        if context and "url" in context:
            return context["url"]
        words = goal.split()
        for word in words:
            if "." in word and not word.endswith("."):
                return f"https://{word}"
        return "https://www.google.com"

    def _extract_search_query(self, goal: str, context: Optional[Dict] = None) -> str:
        if context and "query" in context:
            return context["query"]
        for prefix in ["search for ", "find ", "look for ", "search ", "find"]:
            if prefix in goal.lower():
                idx = goal.lower().index(prefix) + len(prefix)
                return goal[idx:].strip()
        return goal

    def _extract_click_target(self, goal: str, context: Optional[Dict] = None) -> str:
        if context and "target" in context:
            return context["target"]
        for prefix in ["click ", "press ", "select "]:
            if prefix in goal.lower():
                idx = goal.lower().index(prefix) + len(prefix)
                return goal[idx:].strip().strip("'\"")
        return ""

    def _extract_form_info(self, goal: str, context: Optional[Dict] = None) -> Dict[str, str]:
        if context:
            return {"field": context.get("field", ""), "value": context.get("value", "")}
        import re
        match = re.search(r'fill\s+(.+?)\s+with\s+(.+)', goal, re.IGNORECASE)
        if match:
            return {"field": match.group(1).strip(), "value": match.group(2).strip()}
        match = re.search(r'enter\s+(.+?)\s+as\s+(.+)', goal, re.IGNORECASE)
        if match:
            return {"field": match.group(2).strip(), "value": match.group(1).strip()}
        return {"field": "", "value": ""}

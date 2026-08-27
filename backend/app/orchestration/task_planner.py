"""Task planner for decomposing complex requests into subtask graphs."""
import logging
from typing import Any, Dict, List, Optional, Tuple

from backend.app.orchestration.task_graph import TaskGraph, TaskNode, TaskEdge, TaskPriority

logger = logging.getLogger("nova.orchestration.planner")


class TaskPlan:
    """A decomposed plan of subtasks with dependencies."""
    
    def __init__(self, user_goal: str):
        self.user_goal = user_goal
        self.subtasks: List[Dict[str, Any]] = []
        self.dependencies: List[Tuple[int, int]] = []  # (task_index, depends_on_index)
    
    def add_subtask(
        self,
        description: str,
        agent_hint: str = "general",
        priority: str = "normal",
        inputs: Optional[Dict[str, Any]] = None,
    ) -> int:
        """Add a subtask. Returns the index."""
        idx = len(self.subtasks)
        self.subtasks.append({
            "description": description,
            "agent_hint": agent_hint,
            "priority": priority,
            "inputs": inputs or {},
        })
        return idx
    
    def add_dependency(self, task_index: int, depends_on_index: int) -> None:
        """Declare that task_index depends on depends_on_index."""
        self.dependencies.append((task_index, depends_on_index))
    
    def to_task_graph(self) -> TaskGraph:
        """Convert plan to a TaskGraph."""
        graph = TaskGraph()
        nodes: List[TaskNode] = []
        
        for subtask in self.subtasks:
            node = TaskNode(
                agent_type=subtask["agent_hint"],
                task_description=subtask["description"],
                priority=TaskPriority(subtask.get("priority", "normal")),
                inputs=subtask.get("inputs", {}),
            )
            nodes.append(node)
            graph.add_node(node)
        
        for task_idx, dep_idx in self.dependencies:
            if task_idx < len(nodes) and dep_idx < len(nodes):
                graph.add_edge(nodes[task_idx].task_id, nodes[dep_idx].task_id)
        
        return graph


class TaskPlanner:
    """Plans and decomposes complex multi-agent tasks."""
    
    def __init__(self, router: Optional[Any] = None):
        self.router = router
    
    def plan(self, user_goal: str) -> TaskPlan:
        """Create a plan for the user's goal.
        
        For simple tasks: returns a single-subtask plan.
        For complex tasks: decomposes into multiple subtasks with dependencies.
        """
        plan = TaskPlan(user_goal)
        
        # Determine if multi-agent is needed
        needs_multi = False
        if self.router and hasattr(self.router, 'needs_multi_agent'):
            needs_multi = self.router.needs_multi_agent(user_goal)
        
        if not needs_multi:
            # Single agent task
            agent_id = "general"
            if self.router and hasattr(self.router, 'route'):
                agent_id, _ = self.router.route(user_goal)
            plan.add_subtask(
                description=user_goal,
                agent_hint=agent_id,
                priority="normal",
            )
            return plan
        
        # Multi-agent decomposition
        subtask_specs = self._decompose_task(user_goal)
        for spec in subtask_specs:
            plan.add_subtask(
                description=spec["description"],
                agent_hint=spec.get("agent_hint", "general"),
                priority=spec.get("priority", "normal"),
                inputs=spec.get("inputs", {}),
            )
        
        # Add dependencies for tasks that need results from others
        self._add_dependencies(plan, user_goal)
        
        return plan
    
    def _decompose_task(self, user_goal: str) -> List[Dict[str, str]]:
        """Decompose a complex task into subtasks."""
        goal_lower = user_goal.lower()
        subtasks = []
        
        # Detect research component
        research_kw = ["research", "search", "find", "investigate", "compare", "source"]
        if any(kw in goal_lower for kw in research_kw):
            subtasks.append({
                "description": f"Research and gather information for: {user_goal}",
                "agent_hint": "research",
                "priority": "high",
            })
        
        # Detect data analysis component
        data_kw = ["data", "csv", "analyze", "chart", "graph", "statistics"]
        if any(kw in goal_lower for kw in data_kw):
            subtasks.append({
                "description": f"Analyze data and generate insights for: {user_goal}",
                "agent_hint": "data_analysis",
                "priority": "high",
            })
        
        # Detect code component
        code_kw = ["code", "python", "program", "script", "debug"]
        if any(kw in goal_lower for kw in code_kw):
            subtasks.append({
                "description": f"Write and execute code for: {user_goal}",
                "agent_hint": "coding",
                "priority": "high",
            })
        
        # Detect file/document component
        file_kw = ["file", "document", "create", "generate", "save"]
        if any(kw in goal_lower for kw in file_kw):
            subtasks.append({
                "description": f"Generate documents/files for: {user_goal}",
                "agent_hint": "file",
                "priority": "normal",
            })
        
        # Detect writing component
        write_kw = ["write", "summarize", "report", "essay", "draft"]
        if any(kw in goal_lower for kw in write_kw):
            subtasks.append({
                "description": f"Write and format output for: {user_goal}",
                "agent_hint": "writing",
                "priority": "normal",
            })
        
        # Always add verification if multiple subtasks
        if len(subtasks) > 1:
            subtasks.append({
                "description": f"Verify and validate all results for: {user_goal}",
                "agent_hint": "verification",
                "priority": "low",
            })
        
        if not subtasks:
            subtasks.append({
                "description": user_goal,
                "agent_hint": "general",
                "priority": "normal",
            })
        
        return subtasks
    
    def _add_dependencies(self, plan: TaskPlan, user_goal: str) -> None:
        """Add dependencies between subtasks."""
        subtasks = plan.subtasks
        if len(subtasks) <= 1:
            return
        
        verification_indices = [
            i for i, s in enumerate(subtasks) if s["agent_hint"] == "verification"
        ]
        writing_indices = [
            i for i, s in enumerate(subtasks) if s["agent_hint"] == "writing"
        ]
        file_indices = [
            i for i, s in enumerate(subtasks) if s["agent_hint"] == "file"
        ]
        
        # Writing/file tasks depend on research/data
        for wi in writing_indices:
            for i, s in enumerate(subtasks):
                if i != wi and s["agent_hint"] in ("research", "data_analysis", "coding"):
                    plan.add_dependency(wi, i)
        
        for fi in file_indices:
            for i, s in enumerate(subtasks):
                if i != fi and s["agent_hint"] in ("research", "data_analysis", "coding"):
                    plan.add_dependency(fi, i)
        
        # Verification depends on everything else
        for vi in verification_indices:
            for i in enumerate(subtasks):
                idx = i[0] if isinstance(i, tuple) else i
                if idx != vi:
                    plan.add_dependency(vi, idx)

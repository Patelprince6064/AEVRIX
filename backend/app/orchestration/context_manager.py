"""Context manager controlling what data each agent receives."""
import logging
from typing import Any, Dict, List, Optional

from backend.app.orchestration.task_graph import TaskGraph, TaskNode

logger = logging.getLogger("nova.orchestration.context")


class ContextManager:
    """Prepares and restricts context for each agent execution."""
    
    def build_context(
        self,
        node: TaskNode,
        graph: TaskGraph,
        additional_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        context: Dict[str, Any] = {
            "task": node.task_description,
            "task_id": node.task_id,
            "agent_type": node.agent_type,
            "priority": node.priority.value if hasattr(node.priority, 'value') else node.priority,
        }
        
        if node.inputs:
            context["inputs"] = node.inputs
        
        dep_outputs = {}
        for dep_id in graph.get_dependencies(node.task_id):
            dep_node = graph.get_node(dep_id)
            if dep_node and dep_node.status.value == "completed":
                dep_outputs[dep_id] = {
                    "agent_type": dep_node.agent_type,
                    "outputs": dep_node.outputs,
                }
        if dep_outputs:
            context["dependency_outputs"] = dep_outputs
        
        if additional_context:
            safe_keys = {"conversation_id", "user_id", "file_ids", "memory_context", "memory_service"}
            for key in safe_keys:
                if key in additional_context:
                    context[key] = additional_context[key]
        
        return context
    
    def prepare_aggregation_context(
        self,
        graph: TaskGraph,
        user_goal: str,
    ) -> Dict[str, Any]:
        completed_outputs = {}
        for node in graph.get_all_nodes():
            if node.status.value == "completed" and node.outputs:
                completed_outputs[node.task_id] = {
                    "agent_type": node.agent_type,
                    "task_description": node.task_description,
                    "outputs": node.outputs,
                }
        
        return {
            "user_goal": user_goal,
            "completed_tasks": completed_outputs,
            "task_graph": graph.to_dict(),
        }


class ArtifactManager:
    """Manages agent-generated artifacts with versioning."""
    
    def __init__(self):
        self._artifacts: Dict[str, List[Dict[str, Any]]] = {}
    
    def register_artifact(
        self,
        task_id: str,
        artifact: Dict[str, Any],
    ) -> Dict[str, Any]:
        if task_id not in self._artifacts:
            self._artifacts[task_id] = []
        
        version = len(self._artifacts[task_id]) + 1
        artifact_entry = {
            **artifact,
            "task_id": task_id,
            "version": version,
            "immutable": True,
        }
        self._artifacts[task_id].append(artifact_entry)
        return artifact_entry
    
    def get_artifacts(self, task_id: str) -> List[Dict[str, Any]]:
        return list(self._artifacts.get(task_id, []))
    
    def get_latest_artifact(self, task_id: str) -> Optional[Dict[str, Any]]:
        artifacts = self._artifacts.get(task_id, [])
        return artifacts[-1] if artifacts else None
    
    def get_all_artifacts(self) -> Dict[str, List[Dict[str, Any]]]:
        return dict(self._artifacts)

"""Result aggregator that collects, validates, and merges multi-agent results."""
import logging
from typing import Any, Dict, List, Optional

from backend.app.agents.base import AgentResult
from backend.app.orchestration.task_graph import TaskGraph, TaskNode, TaskStatus

logger = logging.getLogger("nova.orchestration.aggregator")


class ResultAggregator:
    """Collects completed task outputs and produces a unified result."""
    
    def aggregate(
        self,
        graph: TaskGraph,
        user_goal: str,
    ) -> Dict[str, Any]:
        completed = []
        failed = []
        all_artifacts = []
        all_evidence = []
        all_warnings = []
        
        for node in graph.get_all_nodes():
            if node.status == TaskStatus.COMPLETED:
                result_data = node.outputs
                completed.append({
                    "task_id": node.task_id,
                    "agent_type": node.agent_type,
                    "description": node.task_description,
                    "result": result_data,
                })
                all_artifacts.extend(result_data.get("artifacts", []))
                all_evidence.extend(result_data.get("evidence", []))
                all_warnings.extend(result_data.get("warnings", []))
            elif node.status == TaskStatus.FAILED:
                failed.append({
                    "task_id": node.task_id,
                    "agent_type": node.agent_type,
                    "description": node.task_description,
                    "error": node.error or "Unknown error",
                })
        
        summaries = []
        for item in completed:
            result = item.get("result", {})
            if result.get("summary"):
                summaries.append(f"[{item['agent_type']}] {result['summary']}")
        
        overall_status = "completed" if not failed else ("partial" if completed else "failed")
        
        return {
            "status": overall_status,
            "user_goal": user_goal,
            "summary": "\n\n".join(summaries) if summaries else "Task execution completed.",
            "completed_tasks": completed,
            "failed_tasks": failed,
            "artifacts": all_artifacts,
            "evidence": all_evidence,
            "warnings": all_warnings,
            "task_count": len(graph.get_all_nodes()),
            "completed_count": len(completed),
            "failed_count": len(failed),
        }
    
    def resolve_conflicts(
        self,
        results: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        conflicts = []
        seen_keys: Dict[str, List[Any]] = {}
        for result in results:
            data = result.get("result", {}).get("data", {})
            for key, value in data.items():
                if key not in seen_keys:
                    seen_keys[key] = []
                seen_keys[key].append({
                    "agent_type": result.get("agent_type"),
                    "value": value,
                })
        
        for key, values in seen_keys.items():
            if len(values) > 1:
                unique_values = set(str(v["value"]) for v in values)
                if len(unique_values) > 1:
                    conflicts.append({
                        "key": key,
                        "conflicting_values": values,
                        "resolution": "requires_verification",
                    })
        
        return conflicts

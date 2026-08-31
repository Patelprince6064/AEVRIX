"""Task dependency graph for multi-agent orchestration."""
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple
from collections import defaultdict, deque


class TaskStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    WAITING = "waiting"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"
    RETRYING = "retrying"


class TaskPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


PRIORITY_ORDER = {
    TaskPriority.URGENT: 0,
    TaskPriority.HIGH: 1,
    TaskPriority.NORMAL: 2,
    TaskPriority.LOW: 3,
}


@dataclass
class TaskNode:
    """A single node in the task graph."""
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_type: str = "general"
    task_description: str = ""
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.NORMAL
    retry_count: int = 0
    max_retries: int = 3
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    idempotency_key: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    last_heartbeat: Optional[datetime] = None


@dataclass
class TaskEdge:
    """Dependency edge: task_id depends on depends_on_task_id."""
    task_id: str
    depends_on_task_id: str


class TaskGraph:
    """Directed acyclic graph of tasks with dependency management."""

    def __init__(self) -> None:
        self._nodes: Dict[str, TaskNode] = {}
        self._edges: Dict[str, List[str]] = defaultdict(list)
        self._reverse_edges: Dict[str, List[str]] = defaultdict(list)

    def add_node(self, node: TaskNode) -> None:
        """Add a task node to the graph."""
        self._nodes[node.task_id] = node

    def add_edge(self, task_id: str, depends_on_task_id: str) -> None:
        """Add dependency: task_id depends on depends_on_task_id."""
        if task_id not in self._nodes:
            raise ValueError(f"Task {task_id} not found in graph")
        if depends_on_task_id not in self._nodes:
            raise ValueError(f"Dependency task {depends_on_task_id} not found in graph")
        if task_id == depends_on_task_id:
            raise ValueError("Task cannot depend on itself")

        self._edges[task_id].append(depends_on_task_id)
        self._reverse_edges[depends_on_task_id].append(task_id)

        if self._detect_cycle():
            self._edges[task_id].remove(depends_on_task_id)
            self._reverse_edges[depends_on_task_id].remove(task_id)
            raise ValueError(f"Adding dependency would create a cycle")

    def get_node(self, task_id: str) -> Optional[TaskNode]:
        return self._nodes.get(task_id)

    def get_all_nodes(self) -> List[TaskNode]:
        return list(self._nodes.values())

    def get_dependencies(self, task_id: str) -> List[str]:
        """Get tasks that task_id depends on."""
        return list(self._edges.get(task_id, []))

    def get_dependents(self, task_id: str) -> List[str]:
        """Get tasks that depend on task_id."""
        return list(self._reverse_edges.get(task_id, []))

    def get_ready_tasks(self) -> List[TaskNode]:
        """Get tasks whose dependencies are all completed."""
        ready = []
        for task_id, node in self._nodes.items():
            if node.status not in (TaskStatus.PENDING, TaskStatus.QUEUED, TaskStatus.RETRYING):
                continue
            deps = self._edges.get(task_id, [])
            all_deps_met = all(
                self._nodes[dep_id].status == TaskStatus.COMPLETED
                for dep_id in deps
                if dep_id in self._nodes
            )
            if all_deps_met:
                ready.append(node)
        ready.sort(key=lambda n: PRIORITY_ORDER.get(n.priority, 2))
        return ready

    def mark_completed(self, task_id: str, outputs: Optional[Dict[str, Any]] = None) -> None:
        node = self._nodes.get(task_id)
        if node:
            node.status = TaskStatus.COMPLETED
            node.completed_at = datetime.now(tz=timezone.utc)
            if outputs:
                node.outputs = outputs

    def mark_failed(self, task_id: str, error: str = "") -> None:
        node = self._nodes.get(task_id)
        if node:
            node.status = TaskStatus.FAILED
            node.error = error
            node.completed_at = datetime.now(tz=timezone.utc)
            for dep_id in self._reverse_edges.get(task_id, []):
                dep_node = self._nodes.get(dep_id)
                if dep_node and dep_node.status in (TaskStatus.PENDING, TaskStatus.QUEUED, TaskStatus.WAITING):
                    dep_node.status = TaskStatus.BLOCKED

    def mark_cancelled(self, task_id: str) -> None:
        node = self._nodes.get(task_id)
        if node:
            node.status = TaskStatus.CANCELLED
            for dep_id in self._reverse_edges.get(task_id, []):
                dep_node = self._nodes.get(dep_id)
                if dep_node and dep_node.status not in (TaskStatus.COMPLETED, TaskStatus.CANCELLED, TaskStatus.FAILED):
                    self.mark_cancelled(dep_id)

    def is_complete(self) -> bool:
        """Check if all tasks are in terminal states."""
        return all(
            n.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED)
            for n in self._nodes.values()
        )

    def has_failures(self) -> bool:
        return any(n.status == TaskStatus.FAILED for n in self._nodes.values())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": {
                tid: {
                    "task_id": n.task_id,
                    "agent_type": n.agent_type,
                    "task_description": n.task_description,
                    "status": n.status.value,
                    "priority": n.priority.value,
                    "retry_count": n.retry_count,
                    "error": n.error,
                }
                for tid, n in self._nodes.items()
            },
            "edges": dict(self._edges),
        }

    def _detect_cycle(self) -> bool:
        """DFS-based cycle detection."""
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {tid: WHITE for tid in self._nodes}

        def dfs(tid: str) -> bool:
            color[tid] = GRAY
            for dep_id in self._edges.get(tid, []):
                if dep_id in color:
                    if color[dep_id] == GRAY:
                        return True
                    if color[dep_id] == WHITE and dfs(dep_id):
                        return True
            color[tid] = BLACK
            return False

        for tid in self._nodes:
            if color[tid] == WHITE and dfs(tid):
                return True
        return False

    def topological_sort(self) -> List[str]:
        """Return task IDs in topological order."""
        in_degree = {tid: len(self._edges.get(tid, [])) for tid in self._nodes}

        queue = deque([tid for tid, deg in in_degree.items() if deg == 0])
        result: List[str] = []
        while queue:
            tid = queue.popleft()
            result.append(tid)
            for dep_id in self._reverse_edges.get(tid, []):
                if dep_id in in_degree:
                    in_degree[dep_id] -= 1
                    if in_degree[dep_id] == 0:
                        queue.append(dep_id)
        return result

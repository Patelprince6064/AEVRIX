"""Task scheduler managing concurrency, prioritization, and task lifecycle."""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine, Dict, List, Optional

from backend.app.orchestration.task_graph import TaskGraph, TaskNode, TaskStatus, TaskPriority

logger = logging.getLogger("nova.orchestration.scheduler")


class TaskScheduler:
    """Manages task scheduling, concurrency control, and lifecycle transitions."""
    
    def __init__(
        self,
        max_concurrent: int = 4,
        max_parallel_subtasks: int = 6,
        poll_interval: float = 1.0,
        max_task_duration: float = 600.0,
    ):
        self.max_concurrent = max_concurrent
        self.max_parallel_subtasks = max_parallel_subtasks
        self.poll_interval = poll_interval
        self.max_task_duration = max_task_duration
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._task_start_times: Dict[str, datetime] = {}
        self._queued_nodes: Dict[str, TaskNode] = {}
    
    def can_start_new(self) -> bool:
        """Check if we can start another concurrent task."""
        queued_count = sum(
            1 for n in self._queued_nodes.values()
            if n.status == TaskStatus.QUEUED
        )
        return (len(self._running_tasks) + queued_count) < self.max_concurrent
    
    def schedule_ready_tasks(self, graph: TaskGraph) -> List[TaskNode]:
        """Find and mark ready tasks for execution."""
        ready = graph.get_ready_tasks()
        schedulable = []
        for node in ready:
            if not self.can_start_new():
                break
            if len(schedulable) >= self.max_parallel_subtasks:
                break
            node.status = TaskStatus.QUEUED
            self._queued_nodes[node.task_id] = node
            schedulable.append(node)
        return schedulable
    
    def register_running(self, task_id: str, asyncio_task: asyncio.Task) -> None:
        """Register a running async task."""
        self._running_tasks[task_id] = asyncio_task
        self._task_start_times[task_id] = datetime.now(tz=timezone.utc)
    
    def unregister_running(self, task_id: str) -> None:
        """Remove a completed task from running registry."""
        self._running_tasks.pop(task_id, None)
        self._task_start_times.pop(task_id, None)
        self._queued_nodes.pop(task_id, None)
    
    def cancel_task(self, task_id: str) -> bool:
        """Cancel a running async task."""
        at = self._running_tasks.get(task_id)
        if at and not at.done():
            at.cancel()
            self.unregister_running(task_id)
            return True
        self._queued_nodes.pop(task_id, None)
        return False
    
    def cancel_all(self) -> int:
        """Cancel all running tasks. Returns count of cancelled tasks."""
        count = 0
        for task_id in list(self._running_tasks.keys()):
            if self.cancel_task(task_id):
                count += 1
        return count
    
    def check_timeouts(self, graph: TaskGraph) -> List[str]:
        """Check for timed-out tasks. Returns list of timed-out task IDs."""
        timed_out = []
        now = datetime.now(tz=timezone.utc)
        for task_id, start_time in list(self._task_start_times.items()):
            elapsed = (now - start_time).total_seconds()
            if elapsed > self.max_task_duration:
                node = graph.get_node(task_id)
                if node and node.status == TaskStatus.RUNNING:
                    node.status = TaskStatus.FAILED
                    node.error = f"Task timed out after {elapsed:.1f}s"
                    timed_out.append(task_id)
                    self.cancel_task(task_id)
        return timed_out
    
    @property
    def running_count(self) -> int:
        return len(self._running_tasks)
    
    @property
    def running_task_ids(self) -> List[str]:
        return list(self._running_tasks.keys())

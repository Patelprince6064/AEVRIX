"""Cancellation manager for orchestrated task lifecycle."""
import asyncio
import logging
from typing import Dict, Optional, Set

from backend.app.orchestration.task_graph import TaskGraph, TaskStatus

logger = logging.getLogger("nova.orchestration.cancellation")


class CancellationManager:
    """Manages cancellation signals for orchestrated tasks and their subtasks."""
    
    def __init__(self):
        self._cancel_events: Dict[str, asyncio.Event] = {}
        self._cancelled_tasks: Set[str] = set()
    
    def register_task(self, task_id: str) -> asyncio.Event:
        """Register a task and return its cancellation event."""
        event = asyncio.Event()
        self._cancel_events[task_id] = event
        return event
    
    def unregister_task(self, task_id: str) -> None:
        """Remove a task from cancellation tracking."""
        self._cancel_events.pop(task_id, None)
        self._cancelled_tasks.discard(task_id)
    
    def cancel(self, task_id: str) -> bool:
        """Signal cancellation for a task."""
        event = self._cancel_events.get(task_id)
        if event:
            event.set()
            self._cancelled_tasks.add(task_id)
            logger.info(f"Cancellation signal sent for task {task_id}")
            return True
        return False
    
    def cancel_all(self, graph: Optional[TaskGraph] = None) -> int:
        """Cancel all registered tasks and optionally mark graph nodes."""
        count = 0
        for task_id in list(self._cancel_events.keys()):
            if self.cancel(task_id):
                count += 1
        
        if graph:
            for node in graph.get_all_nodes():
                if node.status not in (TaskStatus.COMPLETED, TaskStatus.CANCELLED, TaskStatus.FAILED):
                    graph.mark_cancelled(node.task_id)
        
        return count
    
    def is_cancelled(self, task_id: str) -> bool:
        """Check if a task has been cancelled."""
        if task_id in self._cancelled_tasks:
            return True
        event = self._cancel_events.get(task_id)
        return event is not None and event.is_set()
    
    def get_event(self, task_id: str) -> Optional[asyncio.Event]:
        """Get the cancellation event for a task."""
        return self._cancel_events.get(task_id)
    
    @property
    def cancelled_count(self) -> int:
        return len(self._cancelled_tasks)

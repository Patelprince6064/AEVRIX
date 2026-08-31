"""In-memory async job queue for background task execution."""
import asyncio
import logging
from collections import OrderedDict
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine, Dict, List, Optional

from backend.app.jobs.job import Job, JobStatus

logger = logging.getLogger("nova.jobs")


class JobQueue:
    """Async job queue with priority and concurrency control."""
    
    def __init__(self, max_size: int = 100, max_concurrent: int = 4):
        self.max_size = max_size
        self.max_concurrent = max_concurrent
        self._pending: OrderedDict[str, Job] = OrderedDict()
        self._running: Dict[str, asyncio.Task] = {}
        self._completed: Dict[str, Job] = {}
        self._handlers: Dict[str, Callable[..., Coroutine]] = {}
    
    def register_handler(self, job_type: str, handler: Callable[..., Coroutine]) -> None:
        """Register a coroutine handler for a job type."""
        self._handlers[job_type] = handler
    
    def enqueue(self, job: Job, job_type: str = "default") -> str:
        """Enqueue a job. Returns the job ID."""
        if len(self._pending) >= self.max_size:
            raise RuntimeError(f"Job queue full (max {self.max_size})")
        job.status = JobStatus.PENDING
        self._pending[job.id] = job
        logger.info(f"Job {job.id} enqueued (type={job_type})")
        return job.id
    
    def dequeue(self) -> Optional[Job]:
        """Dequeue the next pending job."""
        if not self._pending:
            return None
        job_id, job = self._pending.popitem(last=False)
        return job
    
    async def start_next(self) -> bool:
        """Start the next pending job if under concurrency limit."""
        if len(self._running) >= self.max_concurrent:
            return False
        
        job = self.dequeue()
        if not job:
            return False
        
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(tz=timezone.utc)
        
        # Find handler
        job_type = job.metadata.get("type", "default")
        handler = self._handlers.get(job_type)
        
        if handler:
            async def _run():
                try:
                    result = await handler(job)
                    job.status = JobStatus.COMPLETED
                    job.result = result
                    job.completed_at = datetime.now(tz=timezone.utc)
                except asyncio.CancelledError:
                    job.status = JobStatus.CANCELLED
                except Exception as e:
                    job.status = JobStatus.FAILED
                    job.error = str(e)
                    job.completed_at = datetime.now(tz=timezone.utc)
                finally:
                    self._running.pop(job.id, None)
                    self._completed[job.id] = job
            
            task = asyncio.create_task(_run())
            self._running[job.id] = task
        else:
            job.status = JobStatus.FAILED
            job.error = f"No handler for job type '{job_type}'"
            job.completed_at = datetime.now(tz=timezone.utc)
            self._completed[job.id] = job
        
        return True
    
    def cancel(self, job_id: str) -> bool:
        """Cancel a running job."""
        task = self._running.get(job_id)
        if task and not task.done():
            task.cancel()
            return True
        # Also remove from pending
        if job_id in self._pending:
            job = self._pending.pop(job_id)
            job.status = JobStatus.CANCELLED
            self._completed[job_id] = job
            return True
        return False
    
    def get_job(self, job_id: str) -> Optional[Job]:
        """Get a job by ID from any state."""
        if job_id in self._pending:
            return self._pending[job_id]
        if job_id in self._completed:
            return self._completed[job_id]
        return None
    
    def list_pending(self) -> List[Job]:
        return list(self._pending.values())
    
    def list_running(self) -> List[Job]:
        return [j for j in self._pending.values() if j.status == JobStatus.RUNNING]
    
    @property
    def pending_count(self) -> int:
        return len(self._pending)
    
    @property
    def running_count(self) -> int:
        return len(self._running)

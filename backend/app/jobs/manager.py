"""Background job manager coordinating queue and orchestration."""
import asyncio
import logging
from typing import Any, Dict, Optional

from backend.app.core.config import get_settings
from backend.app.jobs.job import Job, JobStatus
from backend.app.jobs.queue import JobQueue

logger = logging.getLogger("nova.jobs.manager")


class JobManager:
    """Manages background job lifecycle and orchestrator integration."""
    
    def __init__(self, settings: Optional[Any] = None):
        self.settings = settings or get_settings()
        self.queue = JobQueue(
            max_size=self.settings.MAX_TASK_QUEUE_SIZE,
            max_concurrent=self.settings.MAX_CONCURRENT_AGENTS,
        )
        self._orchestrator = None
    
    def set_orchestrator(self, orchestrator: Any) -> None:
        """Set the orchestrator for job execution."""
        self._orchestrator = orchestrator
        self.queue.register_handler("orchestration", self._run_orchestration)
    
    async def submit_task(
        self,
        user_goal: str,
        conversation_id: Optional[str] = None,
        user_id: str = "default_user",
        additional_context: Optional[Dict[str, Any]] = None,
    ) -> Job:
        """Submit a task for background execution."""
        job = Job(
            metadata={
                "type": "orchestration",
                "user_goal": user_goal,
                "conversation_id": conversation_id,
                "user_id": user_id,
                "additional_context": additional_context or {},
            }
        )
        self.queue.enqueue(job, job_type="orchestration")
        logger.info(f"Background job submitted: {job.id} for task: {user_goal[:100]}")
        return job
    
    async def _run_orchestration(self, job: Job) -> Dict[str, Any]:
        """Execute orchestration as a background job."""
        if not self._orchestrator:
            raise RuntimeError("Orchestrator not configured for job manager")
        
        meta = job.metadata
        results = []
        async for event in self._orchestrator.execute(
            user_goal=meta["user_goal"],
            conversation_id=meta.get("conversation_id"),
            user_id=meta.get("user_id", "default_user"),
            additional_context=meta.get("additional_context"),
        ):
            results.append(event.to_dict())
        
        return {"events": results}
    
    async def process_queue(self) -> None:
        """Process pending jobs in the queue."""
        await self.queue.start_next()
    
    def get_job(self, job_id: str) -> Optional[Job]:
        return self.queue.get_job(job_id)
    
    def cancel_job(self, job_id: str) -> bool:
        return self.queue.cancel(job_id)

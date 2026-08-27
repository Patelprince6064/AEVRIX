"""Tests for background job system."""
import asyncio
import pytest
from backend.app.jobs.job import Job, JobStatus
from backend.app.jobs.queue import JobQueue


class TestJob:
    def test_creation(self):
        job = Job()
        assert job.status == JobStatus.PENDING
        assert job.id is not None

    def test_to_dict(self):
        job = Job(metadata={"type": "test"})
        d = job.to_dict()
        assert d["status"] == "pending"
        assert d["metadata"]["type"] == "test"


class TestJobQueue:
    def test_enqueue_dequeue(self):
        queue = JobQueue()
        job = Job()
        queue.enqueue(job, job_type="test")
        assert queue.pending_count == 1

        dequeued = queue.dequeue()
        assert dequeued is not None
        assert dequeued.id == job.id
        assert queue.pending_count == 0

    def test_queue_full(self):
        queue = JobQueue(max_size=1)
        queue.enqueue(Job())
        with pytest.raises(RuntimeError, match="full"):
            queue.enqueue(Job())

    def test_cancel_pending(self):
        queue = JobQueue()
        job = Job()
        queue.enqueue(job)
        assert queue.cancel(job.id) is True

    def test_get_job(self):
        queue = JobQueue()
        job = Job()
        queue.enqueue(job)
        assert queue.get_job(job.id) is not None

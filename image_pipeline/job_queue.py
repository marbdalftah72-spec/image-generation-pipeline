"""Priority job queue with retries, cancellation, and draining."""
import heapq
import itertools

from .errors import NotFoundError, QueueError
from .models import Job


class JobQueue:
    """Higher priority numbers run first; FIFO within a priority."""

    def __init__(self, pipeline=None, store=None):
        self.pipeline = pipeline
        self.store = store
        self._heap = []
        self._counter = itertools.count()
        self.jobs = {}

    def enqueue(self, request, priority=5, max_attempts=3):
        if not 0 <= priority <= 10:
            raise QueueError("priority must be between 0 and 10")
        job = Job(request=request, priority=priority, max_attempts=max_attempts)
        self.jobs[job.id] = job
        heapq.heappush(self._heap, (-priority, next(self._counter), job.id))
        if self.store:
            self.store.save_job(job)
        return job

    def get(self, job_id):
        if job_id not in self.jobs:
            raise NotFoundError(f"job not found: {job_id}")
        return self.jobs[job_id]

    def cancel(self, job_id):
        job = self.get(job_id)
        if job.status in ("completed", "failed"):
            raise QueueError(f"cannot cancel a {job.status} job")
        job.status = "cancelled"
        job.touch()
        if self.store:
            self.store.save_job(job)
        return job

    def pending(self):
        return [j for j in self.jobs.values() if j.status == "queued"]

    def stats(self):
        counts = {}
        for job in self.jobs.values():
            counts[job.status] = counts.get(job.status, 0) + 1
        return {"total": len(self.jobs), "by_status": counts,
                "pending": len(self.pending())}

    def process_next(self, save=None):
        while self._heap:
            _, _, job_id = heapq.heappop(self._heap)
            job = self.jobs[job_id]
            if job.status != "queued":
                continue
            return self._run(job, save=save)
        return None

    def _run(self, job, save=None):
        if self.pipeline is None:
            raise QueueError("queue has no pipeline attached")
        job.status = "running"
        job.attempts += 1
        job.touch()
        try:
            result = self.pipeline.generate(job.request, save=save)
        except Exception as exc:
            job.error = str(exc)
            if job.attempts < job.max_attempts:
                job.status = "queued"
                heapq.heappush(self._heap,
                               (-job.priority, next(self._counter), job.id))
            else:
                job.status = "failed"
            job.touch()
            if self.store:
                self.store.save_job(job)
            return job
        job.status = "completed"
        job.result_id = result.id
        job.error = ""
        job.touch()
        if self.store:
            self.store.add_result(result)
            self.store.save_job(job)
        return job

    def drain(self, max_jobs=None, save=None):
        processed = []
        while True:
            if max_jobs is not None and len(processed) >= max_jobs:
                break
            job = self.process_next(save=save)
            if job is None:
                break
            # A re-queued retryable job would loop forever in drain; stop
            # counting it after its attempts are exhausted by _run logic,
            # but guard against pathological infinite retries.
            processed.append(job)
            if len(processed) > 10000:
                break
        return processed

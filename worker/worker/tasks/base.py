"""Base task class."""
import asyncio
import time
from datetime import datetime, timedelta
from typing import Any, Optional
from uuid import UUID

import redis.asyncio as aioredis
from celery import Task
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from worker.config import settings
from worker.db import AsyncSessionLocal
from worker.logging_conf import get_logger
from worker.metrics import job_duration_seconds, job_retries_total, jobs_completed_total
from worker.models import AuditLog, Job, JobStatus, JobType

logger = get_logger(__name__)


async def check_cancel_flag(job_id: str) -> bool:
    """Check if job has been canceled."""
    redis_client = await aioredis.from_url(settings.redis_url)
    try:
        result = await redis_client.get(f"cancel:{job_id}")
        return result is not None
    finally:
        await redis_client.aclose()


class BaseTask(Task):
    """Base task class with common functionality."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize base task."""
        if args or kwargs:
            # Only call super if we have arguments (when Celery creates the task)
            super().__init__(*args, **kwargs)
        self.redis_client: Optional[aioredis.Redis] = None

    async def load_job(self, job_id: str, session: AsyncSession) -> Optional[Job]:
        """Load job from database."""
        result = await session.execute(select(Job).where(Job.id == UUID(job_id)))
        return result.scalar_one_or_none()

    async def update_job_status(
        self,
        job_id: str,
        session: AsyncSession,
        status: JobStatus,
        result: Optional[dict[str, Any]] = None,
        error: Optional[dict[str, Any]] = None,
    ) -> None:
        """Update job status in database."""
        job = await self.load_job(job_id, session)
        if not job:
            logger.error("job_not_found", job_id=job_id)
            return

        job.status = status
        job.updated_at = datetime.utcnow()

        if result is not None:
            job.result = result
        if error is not None:
            job.error = error

        # Create audit log
        audit_log = AuditLog(
            job_id=job.id,
            event=f"job_{status.value.lower()}",
            details={"status": status.value, "result": result, "error": error},
        )
        session.add(audit_log)

        await session.commit()

        # Record metrics
        jobs_completed_total.labels(type=job.type.value, status=status.value).inc()

    async def process_job_async(self, job_id: str) -> dict[str, Any]:
        """Process job asynchronously (override in subclasses)."""
        raise NotImplementedError("Subclasses must implement process_job_async")

    def run(self, job_id: str) -> dict[str, Any]:
        """Run task synchronously (wraps async execution)."""
        start_time = time.time()
        job_type = "unknown"

        try:
            # Run async code in event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            try:
                result = loop.run_until_complete(self.process_job_with_db(job_id))
                duration = time.time() - start_time

                # Get job type for metrics
                loop.run_until_complete(self._get_job_type(job_id, job_type))

                job_duration_seconds.labels(type=job_type).observe(duration)

                return result
            finally:
                loop.close()

        except Exception as e:
            duration = time.time() - start_time
            logger.exception("task_failed", job_id=job_id, error=str(e))
            raise

    async def _get_job_type(self, job_id: str, default: str) -> str:
        """Get job type for metrics."""
        from worker.db import AsyncSessionLocal
        
        async with AsyncSessionLocal() as session:
            job = await self.load_job(job_id, session)
            if job:
                return job.type.value
            return default

    async def process_job_with_db(self, job_id: str) -> dict[str, Any]:
        """Process job with database operations."""
        from worker.db import AsyncSessionLocal
        
        async with AsyncSessionLocal() as session:
            # Load job
            job = await self.load_job(job_id, session)
            if not job:
                raise ValueError(f"Job {job_id} not found")

            # Check if canceled
            if await check_cancel_flag(job_id):
                await self.update_job_status(job_id, session, JobStatus.CANCELED)
                return {"status": "canceled"}

            # Update to RUNNING
            job.status = JobStatus.RUNNING
            job.attempts += 1
            job.updated_at = datetime.utcnow()

            # Create audit log
            audit_log = AuditLog(
                job_id=job.id,
                event="job_started",
                details={"attempt": job.attempts},
            )
            session.add(audit_log)

            await session.commit()

            # Record retry if not first attempt
            if job.attempts > 1:
                job_retries_total.labels(type=job.type.value).inc()

            try:
                # Process job
                result = await self.process_job_async(job_id)

                # Update to SUCCEEDED
                await self.update_job_status(job_id, session, JobStatus.SUCCEEDED, result=result)

                return result

            except Exception as e:
                logger.exception("job_processing_failed", job_id=job_id, error=str(e))

                # Check retries
                if job.attempts < job.max_retries:
                    # Calculate next run time with backoff
                    from worker.utils.retry import calculate_backoff

                    backoff_seconds = calculate_backoff(job.attempts, job.backoff)
                    job.status = JobStatus.PENDING
                    job.next_run_at = datetime.utcnow().replace(
                        microsecond=0
                    ) + timedelta(seconds=int(backoff_seconds))
                    job.updated_at = datetime.utcnow()

                    audit_log = AuditLog(
                        job_id=job.id,
                        event="job_retry_scheduled",
                        details={"attempt": job.attempts, "next_run_at": str(job.next_run_at)},
                    )
                    session.add(audit_log)

                    await session.commit()

                    # Re-raise to trigger Celery retry
                    raise

                # Max retries reached
                error_details = {
                    "message": str(e),
                    "type": type(e).__name__,
                    "attempts": job.attempts,
                }
                await self.update_job_status(job_id, session, JobStatus.FAILED, error=error_details)

                raise


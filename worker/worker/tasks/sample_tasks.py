"""Sample tasks."""
import asyncio
from typing import Any

from celery import Task

from worker.logging_conf import get_logger
from worker.tasks.base import BaseTask

logger = get_logger(__name__)


class EchoTask(BaseTask):
    """Echo task for demonstration."""

    async def process_job_async(self, job_id: str) -> dict[str, Any]:
        """Process echo job."""
        from worker.db import AsyncSessionLocal
        from worker.models import Job
        from sqlalchemy import select

        async with AsyncSessionLocal() as session:
            from uuid import UUID

            result = await session.execute(select(Job).where(Job.id == UUID(job_id)))
            job = result.scalar_one_or_none()

            if not job:
                raise ValueError(f"Job {job_id} not found")

            payload = job.payload
            message = payload.get("message", "Hello, World!")

            logger.info("echo_task", job_id=job_id, message=message)

            # Check for cancel flag
            from worker.tasks.base import check_cancel_flag

            if await check_cancel_flag(job_id):
                return {"status": "canceled"}

            # Simulate work
            await asyncio.sleep(0.1)

            result = {
                "message": message,
                "echoed": True,
            }

            return result


# Register task
from worker.celery_app import celery_app

@celery_app.task(bind=True, base=EchoTask, name="worker.tasks.sample_tasks.process_job")
def process_job(self: EchoTask, job_id: str) -> dict[str, Any]:
    """Process echo job (Celery wrapper)."""
    # Call the base class run method directly
    return BaseTask.run(self, job_id)


"""Data fetching tasks."""
import asyncio
import hashlib
from typing import Any

import httpx
from celery import Task

from worker.logging_conf import get_logger
from worker.tasks.base import BaseTask

logger = get_logger(__name__)


class DataFetchTask(BaseTask):
    """Task for fetching data from URLs."""

    async def process_job_async(self, job_id: str) -> dict[str, Any]:
        """Process data fetch job."""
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
            url = payload.get("url")
            timeout = payload.get("timeout", 10)
            headers = payload.get("headers", {})

            if not url:
                raise ValueError("URL is required in payload")

            logger.info("fetching_url", job_id=job_id, url=url)

            # Check for cancel flag periodically
            from worker.tasks.base import check_cancel_flag

            if await check_cancel_flag(job_id):
                return {"status": "canceled"}

            # Fetch URL
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(url, headers=headers, follow_redirects=True)

                # Check for cancel flag again
                if await check_cancel_flag(job_id):
                    return {"status": "canceled"}

                content = response.content
                content_length = len(content)
                sha256 = hashlib.sha256(content).hexdigest()

                # Simulate work with sleep
                await asyncio.sleep(0.1)

                result = {
                    "status_code": response.status_code,
                    "content_length": content_length,
                    "sha256": sha256,
                    "url": url,
                }

                logger.info("url_fetched", job_id=job_id, status_code=response.status_code, content_length=content_length)

                return result


# Register task
from worker.celery_app import celery_app

@celery_app.task(bind=True, base=DataFetchTask, name="worker.tasks.data_tasks.process_job")
def process_job(self: DataFetchTask, job_id: str) -> dict[str, Any]:
    """Process data fetch job (Celery wrapper)."""
    # Call the base class run method directly
    return BaseTask.run(self, job_id)


"""Report generation tasks."""
import asyncio
import json
import os
from pathlib import Path
from typing import Any

from celery import Task

from worker.logging_conf import get_logger
from worker.tasks.base import BaseTask

logger = get_logger(__name__)


class ReportGenTask(BaseTask):
    """Task for generating reports."""

    async def process_job_async(self, job_id: str) -> dict[str, Any]:
        """Process report generation job."""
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
            dataset_id = payload.get("dataset_id")
            rows = payload.get("rows", 10000)

            if not dataset_id:
                raise ValueError("dataset_id is required in payload")

            logger.info("generating_report", job_id=job_id, dataset_id=dataset_id, rows=rows)

            # Check for cancel flag periodically
            from worker.tasks.base import check_cancel_flag

            if await check_cancel_flag(job_id):
                return {"status": "canceled"}

            # Simulate CPU work (process rows)
            processed_rows = 0
            chunk_size = 1000

            for i in range(0, rows, chunk_size):
                # Check for cancel flag periodically
                if await check_cancel_flag(job_id):
                    return {"status": "canceled"}

                # Simulate processing
                chunk_end = min(i + chunk_size, rows)
                processed_rows = chunk_end

                # Simulate work with sleep
                await asyncio.sleep(0.01)

            # Create artifact directory
            artifact_dir = Path("/tmp/artifacts")
            artifact_dir.mkdir(parents=True, exist_ok=True)

            # Write artifact
            artifact_path = artifact_dir / f"{job_id}.json"
            artifact_data = {
                "job_id": job_id,
                "dataset_id": dataset_id,
                "rows": rows,
                "processed_rows": processed_rows,
                "artifact_path": str(artifact_path),
            }

            with open(artifact_path, "w") as f:
                json.dump(artifact_data, f, indent=2)

            logger.info("report_generated", job_id=job_id, artifact_path=str(artifact_path))

            return artifact_data


# Register task
from worker.celery_app import celery_app

@celery_app.task(bind=True, base=ReportGenTask, name="worker.tasks.report_tasks.process_job")
def process_job(self: ReportGenTask, job_id: str) -> dict[str, Any]:
    """Process report generation job (Celery wrapper)."""
    # Call the base class run method directly
    return BaseTask.run(self, job_id)


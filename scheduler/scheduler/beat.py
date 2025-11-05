"""Celery Beat scheduler with database-backed schedules."""
import asyncio
import os
import time
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

import pytz
from celery import Celery
from croniter import croniter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

from scheduler.config import settings
from scheduler.logging_conf import get_logger, setup_logging
from scheduler.models import Job, JobStatus, JobType, Schedule

setup_logging()
logger = get_logger(__name__)

# Async engine for database access
async_engine = create_async_engine(
    settings.postgres_url,
    echo=False,
    poolclass=NullPool,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    async_engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Celery app for enqueueing jobs
celery_app = Celery("scheduler")
celery_app.config_from_object(
    {
        "broker_url": settings.celery_broker_url,
        "result_backend": settings.celery_broker_url,
        "task_serializer": "json",
        "accept_content": ["json"],
        "result_serializer": "json",
        "timezone": "UTC",
        "enable_utc": True,
    }
)


def get_queue_for_priority(priority: int) -> str:
    """Get queue name for priority."""
    if priority <= 1:
        return "high"
    elif priority <= 5:
        return "default"
    else:
        return "low"


async def load_schedules(session: AsyncSession) -> list[Schedule]:
    """Load enabled schedules from database."""
    result = await session.execute(select(Schedule).where(Schedule.enabled == True))
    schedules = result.scalars().all()
    return list(schedules)


async def enqueue_scheduled_job(schedule: Schedule, session: AsyncSession) -> None:
    """Enqueue a job for a schedule."""
    # Create job
    job = Job(
        type=schedule.task_type,
        payload=schedule.payload,
        priority=5,  # Default priority
        status=JobStatus.PENDING,
        max_retries=3,
        backoff="exponential",
    )

    session.add(job)
    await session.flush()

    # Enqueue to Celery
    # Map task type to task name
    task_name_map = {
        "data_fetch": "worker.tasks.data_tasks.process_job",
        "report_gen": "worker.tasks.report_tasks.process_job",
        "custom": "worker.tasks.sample_tasks.process_job",
    }
    task_name = task_name_map.get(schedule.task_type.value, "worker.tasks.sample_tasks.process_job")
    queue = get_queue_for_priority(job.priority)

    celery_app.send_task(
        task_name,
        args=[str(job.id)],
        queue=queue,
        task_id=str(job.id),
    )

    # Update schedule
    schedule.last_enqueued_at = datetime.utcnow()
    await session.commit()

    logger.info(
        "job_enqueued_from_schedule",
        schedule_id=str(schedule.id),
        job_id=str(job.id),
        task_type=schedule.task_type.value,
    )


def should_enqueue_schedule(schedule: Schedule, now: datetime) -> bool:
    """Check if schedule should be enqueued."""
    if not schedule.enabled:
        return False

    # Get timezone
    try:
        tz = pytz.timezone(schedule.timezone)
    except Exception:
        tz = pytz.UTC

    # Convert now to schedule timezone
    now_tz = now.astimezone(tz)

    # Calculate next run time
    if schedule.last_enqueued_at:
        # Use last enqueued time as base
        base_time = schedule.last_enqueued_at.astimezone(tz)
    else:
        # Use creation time as base
        base_time = schedule.created_at.astimezone(tz)

    # Parse cron expression
    try:
        cron = croniter(schedule.cron, base_time)
        next_run = cron.get_next(datetime)
        
        # Make next_run timezone-aware
        if next_run.tzinfo is None:
            next_run = tz.localize(next_run)
        else:
            next_run = next_run.astimezone(tz)

        # Check if it's time to run (allow 5 second tolerance)
        time_diff = (now_tz - next_run).total_seconds()
        return -5 <= time_diff <= 60  # Allow 5 seconds before and 60 seconds after
    except Exception as e:
        logger.error("invalid_cron", schedule_id=str(schedule.id), cron=schedule.cron, error=str(e))
        return False


async def process_schedules() -> None:
    """Process schedules and enqueue jobs."""
    async with AsyncSessionLocal() as session:
        schedules = await load_schedules(session)
        now = datetime.utcnow()

        for schedule in schedules:
            if should_enqueue_schedule(schedule, now):
                try:
                    await enqueue_scheduled_job(schedule, session)
                except Exception as e:
                    logger.exception(
                        "failed_to_enqueue_schedule",
                        schedule_id=str(schedule.id),
                        error=str(e),
                    )


async def run_scheduler() -> None:
    """Run scheduler loop."""
    logger.info("starting_scheduler", poll_interval=settings.scheduler_poll_interval)

    while True:
        try:
            await process_schedules()
        except Exception as e:
            logger.exception("scheduler_error", error=str(e))

        # Sleep for poll interval
        await asyncio.sleep(settings.scheduler_poll_interval)


def main() -> None:
    """Main entry point."""
    try:
        asyncio.run(run_scheduler())
    except KeyboardInterrupt:
        logger.info("scheduler_stopped")
    except Exception as e:
        logger.exception("scheduler_fatal_error", error=str(e))
        raise


if __name__ == "__main__":
    main()


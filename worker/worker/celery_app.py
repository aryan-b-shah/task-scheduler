"""Celery application configuration."""
import os
from typing import Any

from celery import Celery
from celery.signals import task_postrun, task_prerun

from worker.config import settings
from worker.logging_conf import setup_logging, get_logger

setup_logging()
logger = get_logger(__name__)

# Create Celery app
celery_app = Celery("worker")

# Configure Celery
celery_app.conf.update(
    broker_url=settings.celery_broker_url,
    result_backend=settings.celery_result_backend,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    task_time_limit=settings.celery_task_time_limit,
    task_soft_time_limit=settings.celery_task_soft_time_limit,
    task_autoretry_for=(Exception,),
    task_retry_backoff=True,
    task_retry_backoff_max=600,
    task_retry_jitter=True,
    task_routes={
        "worker.tasks.*.process_job": {"queue": "default"},
    },
    task_default_queue="default",
    task_default_exchange="tasks",
    task_default_exchange_type="direct",
    task_default_routing_key="default",
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Import tasks to register them
from worker.tasks import data_tasks, report_tasks, sample_tasks  # noqa: E402, F401


@task_prerun.connect
def task_prerun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **kwds) -> None:
    """Log task start."""
    logger.info(
        "task_started",
        task_id=task_id,
        task_name=task.name if task else None,
        args=args,
    )


@task_postrun.connect
def task_postrun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, retval=None, state=None, **kwds) -> None:
    """Log task completion."""
    logger.info(
        "task_completed",
        task_id=task_id,
        task_name=task.name if task else None,
        state=state,
    )


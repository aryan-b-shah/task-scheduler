"""Job management endpoints."""
from datetime import datetime
from typing import Optional
from uuid import UUID

import redis.asyncio as aioredis
from celery import Celery
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.deps import APIKey, DatabaseSession, IdempotencyKey, RateLimit
from app.logging_conf import get_logger
from app.metrics import jobs_created_total
from app.models import AuditLog, Job, JobStatus, JobType
from app.schemas import JobCreate, JobListResponse, JobResponse

logger = get_logger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])


def get_celery_app() -> Celery:
    """Get Celery app instance."""
    from celery import Celery

    celery_app = Celery("worker")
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
    return celery_app


def get_queue_for_priority(priority: int) -> str:
    """Get queue name for priority."""
    if priority <= 1:
        return "high"
    elif priority <= 5:
        return "default"
    else:
        return "low"


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    job_data: JobCreate,
    session: DatabaseSession,
    api_key: APIKey,
    rate_limit: RateLimit,
    idempotency_key: IdempotencyKey,
) -> JobResponse:
    """Create a new job."""
    # Check idempotency if key provided
    effective_idempotency_key = idempotency_key or job_data.idempotency_key
    if effective_idempotency_key:
        existing_job = await session.execute(
            select(Job).where(Job.idempotency_key == effective_idempotency_key)
        )
        existing = existing_job.scalar_one_or_none()
        if existing:
            # Return existing job if not terminal
            if existing.status not in (JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELED):
                return JobResponse.model_validate(existing)
            # Return existing even if terminal
            return JobResponse.model_validate(existing)

    # Validate job type
    try:
        job_type = JobType(job_data.type)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid job type: {job_data.type}",
        )

    # Create job
    job = Job(
        type=job_type,
        payload=job_data.payload,
        priority=job_data.priority,
        max_retries=job_data.max_retries,
        backoff=job_data.backoff,
        idempotency_key=effective_idempotency_key,
        tags=",".join(job_data.tags) if job_data.tags else None,
        status=JobStatus.PENDING,
    )

    session.add(job)
    await session.flush()

    # Create audit log
    audit_log = AuditLog(
        job_id=job.id,
        event="job_created",
        details={"priority": job.priority, "type": job.type.value},
    )
    session.add(audit_log)

    # Enqueue to Celery
    celery_app = get_celery_app()
    # Map job type to task name
    task_name_map = {
        "data_fetch": "worker.tasks.data_tasks.process_job",
        "report_gen": "worker.tasks.report_tasks.process_job",
        "custom": "worker.tasks.sample_tasks.process_job",
    }
    task_name = task_name_map.get(job_data.type, "worker.tasks.sample_tasks.process_job")
    queue = get_queue_for_priority(job.priority)

    try:
        celery_app.send_task(
            task_name,
            args=[str(job.id)],
            queue=queue,
            task_id=str(job.id),
        )
    except Exception as e:
        logger.error("failed_to_enqueue_job", job_id=str(job.id), error=str(e))
        # Continue anyway - job is in DB

    await session.commit()

    # Record metrics
    jobs_created_total.labels(type=job.type.value, priority=job.priority).inc()

    return JobResponse.model_validate(job)


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: UUID,
    session: DatabaseSession,
    api_key: APIKey,
    rate_limit: RateLimit,
) -> JobResponse:
    """Get job by ID."""
    result = await session.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    return JobResponse.model_validate(job)


@router.get("", response_model=JobListResponse)
async def list_jobs(
    session: DatabaseSession,
    api_key: APIKey,
    rate_limit: RateLimit,
    status_filter: Optional[str] = Query(None, alias="status"),
    type_filter: Optional[str] = Query(None, alias="type"),
    tag_filter: Optional[str] = Query(None, alias="tag"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> JobListResponse:
    """List jobs with filtering and pagination."""
    query = select(Job)

    # Apply filters
    if status_filter:
        try:
            status_enum = JobStatus(status_filter.upper())
            query = query.where(Job.status == status_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {status_filter}",
            )

    if type_filter:
        try:
            type_enum = JobType(type_filter.lower())
            query = query.where(Job.type == type_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid type: {type_filter}",
            )

    if tag_filter:
        query = query.where(Job.tags.contains(tag_filter))

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    query = query.order_by(Job.created_at.desc()).limit(limit).offset(offset)

    # Execute query
    result = await session.execute(query)
    jobs = result.scalars().all()

    return JobListResponse(
        items=[JobResponse.model_validate(job) for job in jobs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/{job_id}/cancel", response_model=JobResponse)
async def cancel_job(
    job_id: UUID,
    session: DatabaseSession,
    api_key: APIKey,
    rate_limit: RateLimit,
) -> JobResponse:
    """Cancel a job."""
    result = await session.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    if job.status in (JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job {job_id} is already in terminal state: {job.status}",
        )

    # Set cancel flag in Redis
    redis_client = await aioredis.from_url(settings.redis_url)
    await redis_client.set(f"cancel:{job_id}", "1", ex=3600)  # 1 hour expiry
    await redis_client.aclose()

    # Update job status
    job.status = JobStatus.CANCELED
    job.updated_at = datetime.utcnow()

    # Create audit log
    audit_log = AuditLog(
        job_id=job.id,
        event="job_canceled",
        details={},
    )
    session.add(audit_log)

    await session.commit()

    return JobResponse.model_validate(job)


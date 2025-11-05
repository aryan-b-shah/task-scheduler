"""Idempotency utilities."""
import hashlib
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from worker.config import settings
from worker.logging_conf import get_logger

logger = get_logger(__name__)

# Import database session from worker.db
from worker.db import AsyncSessionLocal


async def check_idempotency(idempotency_key: Optional[str]) -> Optional[str]:
    """Check if a job with the same idempotency key already exists.

    Returns:
        Job ID if exists, None otherwise
    """
    if not idempotency_key:
        return None

    async with AsyncSessionLocal() as session:
        from worker.models import Job, JobStatus

        result = await session.execute(
            select(Job.id).where(
                Job.idempotency_key == idempotency_key,
                Job.status.notin_([JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELED]),
            )
        )
        existing_job_id = result.scalar_one_or_none()
        return str(existing_job_id) if existing_job_id else None


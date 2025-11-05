"""Health check endpoints."""
from datetime import datetime
from typing import AsyncGenerator

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.schemas import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])


async def check_postgres(session: AsyncSession) -> str:
    """Check PostgreSQL connection."""
    try:
        result = await session.execute(text("SELECT 1"))
        result.scalar()
        return "ok"
    except Exception as e:
        return f"error: {str(e)}"


async def check_redis() -> str:
    """Check Redis connection."""
    try:
        redis_client = await aioredis.from_url(settings.redis_url)
        await redis_client.ping()
        await redis_client.aclose()
        return "ok"
    except Exception as e:
        return f"error: {str(e)}"


@router.get("/live", response_model=HealthResponse)
async def liveness() -> HealthResponse:
    """Liveness probe."""
    return HealthResponse(
        status="ok",
        timestamp=datetime.utcnow(),
        checks={"liveness": "ok"},
    )


@router.get("/ready", response_model=HealthResponse)
async def readiness(
    session: AsyncSession = Depends(get_db),
) -> HealthResponse:
    """Readiness probe."""
    postgres_status = await check_postgres(session)
    redis_status = await check_redis()

    checks = {
        "postgres": postgres_status,
        "redis": redis_status,
    }

    if postgres_status != "ok" or redis_status != "ok":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=checks,
        )

    return HealthResponse(
        status="ok",
        timestamp=datetime.utcnow(),
        checks=checks,
    )


"""Schedule management endpoints."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import APIKey, DatabaseSession, RateLimit
from app.models import JobType, Schedule
from app.schemas import (
    ScheduleCreate,
    ScheduleListResponse,
    ScheduleResponse,
    ScheduleUpdate,
)

router = APIRouter(prefix="/schedules", tags=["schedules"])


@router.post("", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    schedule_data: ScheduleCreate,
    session: DatabaseSession,
    api_key: APIKey,
    rate_limit: RateLimit,
) -> ScheduleResponse:
    """Create a new schedule."""
    # Validate task type
    try:
        task_type = JobType(schedule_data.task_type)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid task type: {schedule_data.task_type}",
        )

    # Create schedule
    schedule = Schedule(
        name=schedule_data.name,
        cron=schedule_data.cron,
        task_type=task_type,
        payload=schedule_data.payload,
        enabled=schedule_data.enabled,
        timezone=schedule_data.timezone,
    )

    session.add(schedule)
    await session.flush()
    await session.commit()

    return ScheduleResponse.model_validate(schedule)


@router.get("", response_model=ScheduleListResponse)
async def list_schedules(
    session: DatabaseSession,
    api_key: APIKey,
    rate_limit: RateLimit,
    enabled: Optional[bool] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> ScheduleListResponse:
    """List schedules with filtering and pagination."""
    query = select(Schedule)

    # Apply filters
    if enabled is not None:
        query = query.where(Schedule.enabled == enabled)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    query = query.order_by(Schedule.created_at.desc()).limit(limit).offset(offset)

    # Execute query
    result = await session.execute(query)
    schedules = result.scalars().all()

    return ScheduleListResponse(
        items=[ScheduleResponse.model_validate(schedule) for schedule in schedules],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(
    schedule_id: UUID,
    session: DatabaseSession,
    api_key: APIKey,
    rate_limit: RateLimit,
) -> ScheduleResponse:
    """Get schedule by ID."""
    result = await session.execute(select(Schedule).where(Schedule.id == schedule_id))
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule {schedule_id} not found",
        )

    return ScheduleResponse.model_validate(schedule)


@router.patch("/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(
    schedule_id: UUID,
    schedule_data: ScheduleUpdate,
    session: DatabaseSession,
    api_key: APIKey,
    rate_limit: RateLimit,
) -> ScheduleResponse:
    """Update a schedule."""
    result = await session.execute(select(Schedule).where(Schedule.id == schedule_id))
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule {schedule_id} not found",
        )

    # Update fields
    if schedule_data.name is not None:
        schedule.name = schedule_data.name
    if schedule_data.cron is not None:
        schedule.cron = schedule_data.cron
    if schedule_data.task_type is not None:
        try:
            schedule.task_type = JobType(schedule_data.task_type)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid task type: {schedule_data.task_type}",
            )
    if schedule_data.payload is not None:
        schedule.payload = schedule_data.payload
    if schedule_data.timezone is not None:
        schedule.timezone = schedule_data.timezone
    if schedule_data.enabled is not None:
        schedule.enabled = schedule_data.enabled

    schedule.updated_at = datetime.utcnow()

    await session.commit()

    return ScheduleResponse.model_validate(schedule)


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(
    schedule_id: UUID,
    session: DatabaseSession,
    api_key: APIKey,
    rate_limit: RateLimit,
) -> None:
    """Delete a schedule."""
    result = await session.execute(select(Schedule).where(Schedule.id == schedule_id))
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule {schedule_id} not found",
        )

    await session.delete(schedule)
    await session.commit()


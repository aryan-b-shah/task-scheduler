"""Pydantic schemas for API requests and responses."""
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class JobCreate(BaseModel):
    """Schema for creating a job."""

    type: str = Field(..., description="Job type: data_fetch, report_gen, or custom")
    payload: dict[str, Any] = Field(..., description="Job payload")
    priority: int = Field(default=5, ge=0, le=10, description="Priority (0-10, lower is higher)")
    max_retries: int = Field(default=3, ge=0, le=10, description="Maximum retries")
    backoff: str = Field(default="exponential", description="Backoff strategy")
    idempotency_key: Optional[str] = Field(None, max_length=255, description="Idempotency key")
    tags: Optional[list[str]] = Field(None, description="Job tags")

    @field_validator("payload")
    @classmethod
    def validate_payload_size(cls, v: dict[str, Any]) -> dict[str, Any]:
        """Validate payload size."""
        import json

        payload_size = len(json.dumps(v))
        if payload_size > 1_000_000:  # 1MB limit
            raise ValueError("Payload too large (max 1MB)")
        return v


class JobResponse(BaseModel):
    """Schema for job response."""

    id: UUID
    type: str
    payload: dict[str, Any]
    priority: int
    status: str
    attempts: int
    max_retries: int
    backoff: str
    next_run_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    idempotency_key: Optional[str] = None
    result: Optional[dict[str, Any]] = None
    error: Optional[dict[str, Any]] = None
    tags: Optional[list[str]] = None

    model_config = {"from_attributes": True}


class JobListResponse(BaseModel):
    """Schema for job list response."""

    items: list[JobResponse]
    total: int
    limit: int
    offset: int


class ScheduleCreate(BaseModel):
    """Schema for creating a schedule."""

    name: str = Field(..., max_length=255, description="Schedule name")
    cron: str = Field(..., max_length=255, description="Cron expression")
    task_type: str = Field(..., description="Task type")
    payload: dict[str, Any] = Field(..., description="Task payload")
    timezone: str = Field(default="UTC", max_length=100, description="Timezone")
    enabled: bool = Field(default=True, description="Whether schedule is enabled")

    @field_validator("payload")
    @classmethod
    def validate_payload_size(cls, v: dict[str, Any]) -> dict[str, Any]:
        """Validate payload size."""
        import json

        payload_size = len(json.dumps(v))
        if payload_size > 1_000_000:  # 1MB limit
            raise ValueError("Payload too large (max 1MB)")
        return v


class ScheduleUpdate(BaseModel):
    """Schema for updating a schedule."""

    name: Optional[str] = Field(None, max_length=255)
    cron: Optional[str] = Field(None, max_length=255)
    task_type: Optional[str] = None
    payload: Optional[dict[str, Any]] = None
    timezone: Optional[str] = Field(None, max_length=100)
    enabled: Optional[bool] = None


class ScheduleResponse(BaseModel):
    """Schema for schedule response."""

    id: UUID
    name: str
    cron: str
    task_type: str
    payload: dict[str, Any]
    enabled: bool
    timezone: str
    created_at: datetime
    updated_at: datetime
    last_enqueued_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ScheduleListResponse(BaseModel):
    """Schema for schedule list response."""

    items: list[ScheduleResponse]
    total: int
    limit: int
    offset: int


class HealthResponse(BaseModel):
    """Schema for health check response."""

    status: str
    timestamp: datetime
    checks: dict[str, str]


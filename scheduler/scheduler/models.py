"""SQLAlchemy models for scheduler."""
from datetime import datetime
from enum import Enum as PyEnum
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class JobType(str, PyEnum):
    """Job type enumeration."""

    DATA_FETCH = "data_fetch"
    REPORT_GEN = "report_gen"
    CUSTOM = "custom"


class JobStatus(str, PyEnum):
    """Job status enumeration."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELED = "CANCELED"


class Job(Base):
    """Job model."""

    __tablename__ = "jobs"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    type = Column(Enum(JobType), nullable=False)
    payload = Column(JSONB, nullable=False)
    priority = Column(Integer, nullable=False, default=5)
    status = Column(Enum(JobStatus), nullable=False, default=JobStatus.PENDING)
    attempts = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)
    backoff = Column(String(50), nullable=False, default="exponential")
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    idempotency_key = Column(String(255), nullable=True)
    result = Column(JSONB, nullable=True)
    error = Column(JSONB, nullable=True)
    tags = Column(Text, nullable=True)


class Schedule(Base):
    """Schedule model."""

    __tablename__ = "schedules"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)
    cron = Column(String(255), nullable=False)
    task_type = Column(Enum(JobType), nullable=False)
    payload = Column(JSONB, nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    timezone = Column(String(100), nullable=False, default="UTC")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    last_enqueued_at = Column(DateTime(timezone=True), nullable=True)


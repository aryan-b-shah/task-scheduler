"""SQLAlchemy models for worker."""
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
    type = Column(Enum(JobType, values_callable=lambda x: [e.value for e in x]), nullable=False)
    payload = Column(JSONB, nullable=False)
    priority = Column(Integer, nullable=False, default=5)
    status = Column(Enum(JobStatus, values_callable=lambda x: [e.value for e in x]), nullable=False, default=JobStatus.PENDING)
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


class AuditLog(Base):
    """Audit log model."""

    __tablename__ = "audit_logs"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id = Column(PGUUID(as_uuid=True), nullable=True)
    event = Column(String(255), nullable=False)
    details = Column(JSONB, nullable=True)
    at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

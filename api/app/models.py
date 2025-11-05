"""SQLAlchemy database models."""
import enum
from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class JobType(str, enum.Enum):
    """Job type enumeration."""

    DATA_FETCH = "data_fetch"
    REPORT_GEN = "report_gen"
    CUSTOM = "custom"


class JobStatus(str, enum.Enum):
    """Job status enumeration."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELED = "CANCELED"


class Job(Base):
    """Job model."""

    __tablename__ = "jobs"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    type = Column(Enum(JobType, values_callable=lambda x: [e.value for e in x]), nullable=False, index=True)
    payload = Column(JSONB, nullable=False)
    priority = Column(Integer, nullable=False, default=5, index=True)
    status = Column(Enum(JobStatus, values_callable=lambda x: [e.value for e in x]), nullable=False, default=JobStatus.PENDING, index=True)
    attempts = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)
    backoff = Column(String(50), nullable=False, default="exponential")
    next_run_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    idempotency_key = Column(String(255), nullable=True, unique=True, index=True)
    result = Column(JSONB, nullable=True)
    error = Column(JSONB, nullable=True)
    tags = Column(Text, nullable=True)  # Array of tags as comma-separated string

    __table_args__ = (
        Index("idx_jobs_status_priority", "status", "priority"),
        Index("idx_jobs_next_run_at", "next_run_at"),
        Index("idx_jobs_idempotency_key", "idempotency_key"),
    )

    def __repr__(self) -> str:
        return f"<Job(id={self.id}, type={self.type}, status={self.status})>"


class Schedule(Base):
    """Schedule model."""

    __tablename__ = "schedules"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    name = Column(String(255), nullable=False)
    cron = Column(String(255), nullable=False)
    task_type = Column(Enum(JobType, values_callable=lambda x: [e.value for e in x]), nullable=False)
    payload = Column(JSONB, nullable=False)
    enabled = Column(Boolean, nullable=False, default=True, index=True)
    timezone = Column(String(100), nullable=False, default="UTC")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    last_enqueued_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<Schedule(id={self.id}, name={self.name}, enabled={self.enabled})>"


class AuditLog(Base):
    """Audit log model."""

    __tablename__ = "audit_logs"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    job_id = Column(PGUUID(as_uuid=True), nullable=True, index=True)
    event = Column(String(255), nullable=False)
    details = Column(JSONB, nullable=True)
    at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, job_id={self.job_id}, event={self.event})>"


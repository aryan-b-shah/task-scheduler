"""Initial migration

Revision ID: 001_initial
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enums
    job_type_enum = postgresql.ENUM('data_fetch', 'report_gen', 'custom', name='jobtype', create_type=False)
    job_type_enum.create(op.get_bind(), checkfirst=True)
    
    job_status_enum = postgresql.ENUM('PENDING', 'RUNNING', 'SUCCEEDED', 'FAILED', 'CANCELED', name='jobstatus', create_type=False)
    job_status_enum.create(op.get_bind(), checkfirst=True)

    # Create jobs table
    op.create_table(
        'jobs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('type', job_type_enum, nullable=False),
        sa.Column('payload', postgresql.JSONB, nullable=False),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='5'),
        sa.Column('status', job_status_enum, nullable=False, server_default='PENDING'),
        sa.Column('attempts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_retries', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('backoff', sa.String(50), nullable=False, server_default='exponential'),
        sa.Column('next_run_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('idempotency_key', sa.String(255), nullable=True),
        sa.Column('result', postgresql.JSONB, nullable=True),
        sa.Column('error', postgresql.JSONB, nullable=True),
        sa.Column('tags', sa.Text(), nullable=True),
    )

    # Create indexes
    op.create_index('ix_jobs_id', 'jobs', ['id'])
    op.create_index('ix_jobs_type', 'jobs', ['type'])
    op.create_index('ix_jobs_priority', 'jobs', ['priority'])
    op.create_index('ix_jobs_status', 'jobs', ['status'])
    op.create_index('ix_jobs_next_run_at', 'jobs', ['next_run_at'])
    op.create_index('ix_jobs_idempotency_key', 'jobs', ['idempotency_key'])
    op.create_index('idx_jobs_status_priority', 'jobs', ['status', 'priority'])
    # Partial unique index for PostgreSQL (allows NULLs, but enforces uniqueness on non-NULL values)
    op.execute("CREATE UNIQUE INDEX uq_jobs_idempotency_key ON jobs (idempotency_key) WHERE idempotency_key IS NOT NULL")

    # Create schedules table
    op.create_table(
        'schedules',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('cron', sa.String(255), nullable=False),
        sa.Column('task_type', job_type_enum, nullable=False),
        sa.Column('payload', postgresql.JSONB, nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('timezone', sa.String(100), nullable=False, server_default='UTC'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('last_enqueued_at', sa.DateTime(timezone=True), nullable=True),
    )

    op.create_index('ix_schedules_id', 'schedules', ['id'])
    op.create_index('ix_schedules_enabled', 'schedules', ['enabled'])

    # Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('event', sa.String(255), nullable=False),
        sa.Column('details', postgresql.JSONB, nullable=True),
        sa.Column('at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_index('ix_audit_logs_id', 'audit_logs', ['id'])
    op.create_index('ix_audit_logs_job_id', 'audit_logs', ['job_id'])
    op.create_index('ix_audit_logs_at', 'audit_logs', ['at'])


def downgrade() -> None:
    op.drop_table('audit_logs')
    op.drop_table('schedules')
    op.drop_table('jobs')
    
    op.execute('DROP TYPE IF EXISTS jobstatus')
    op.execute('DROP TYPE IF EXISTS jobtype')


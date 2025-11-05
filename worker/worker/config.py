"""Worker configuration."""
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Worker settings."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # Database
    postgres_url: str = "postgresql+asyncpg://postgres:postgres@postgres:5432/scheduler"
    postgres_url_sync: str = "postgresql://postgres:postgres@postgres:5432/scheduler"

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # Celery
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"
    celery_task_time_limit: int = 300
    celery_task_soft_time_limit: int = 240

    # Worker
    worker_concurrency: int = 4

    # Observability
    otel_exporter_otlp_endpoint: Optional[str] = None
    otel_service_name: str = "task-scheduler-worker"
    env: str = "local"
    log_level: str = "INFO"

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.env.lower() == "production"


settings = Settings()


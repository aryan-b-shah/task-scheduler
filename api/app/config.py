"""Application configuration."""
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # Database
    postgres_url: str = "postgresql+asyncpg://postgres:postgres@postgres:5432/scheduler"
    postgres_url_sync: str = "postgresql://postgres:postgres@postgres:5432/scheduler"

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # API
    api_key: str = "devapikey"
    api_rate_limit_per_minute: int = 60

    # Observability
    otel_exporter_otlp_endpoint: Optional[str] = None
    otel_service_name: str = "task-scheduler-api"
    env: str = "local"
    log_level: str = "INFO"

    # Celery
    celery_broker_url: str = "redis://redis:6379/0"

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.env.lower() == "production"


settings = Settings()


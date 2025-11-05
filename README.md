# Task Scheduler

## Overview
A production-ready, scalable task scheduling system built with Python 3.12, FastAPI, Celery, Redis, and PostgreSQL.

## Author
- Aryan Shah

## Architecture

```
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│   Client    │──────▶│  FastAPI    │──────▶│  PostgreSQL │
│             │       │   Service   │       │             │
└─────────────┘       └─────────────┘       └─────────────┘
                              │
                              ▼
                       ┌─────────────┐
                       │    Redis    │
                       │  (Broker)   │
                       └─────────────┘
                              │
                ┌─────────────┴─────────────┐
                ▼                           ▼
        ┌─────────────┐           ┌─────────────┐
        │   Celery    │           │  Celery     │
        │   Worker    │           │    Beat     │
        │  (Tasks)    │           │ (Scheduler) │
        └─────────────┘           └─────────────┘
```

## Features

- **Microservice Architecture**: Separated API, Worker, and Scheduler services
- **Concurrent Job Processing**: Priority queues, retries, exponential backoff
- **Idempotency**: Deduplicate jobs using idempotency keys
- **Scheduled Tasks**: Cron-based scheduling with timezone support
- **Observability**: Structured logging, OpenTelemetry tracing, Prometheus metrics
- **Security**: API key authentication, rate limiting, input validation
- **Developer Experience**: Makefile, devcontainers, pre-commit hooks, CI-ready

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Make (optional, but recommended)

### Setup

1. Clone the repository
2. Copy environment variables:
   ```bash
   cp .env.example .env
   ```
3. Start all services:
   ```bash
   make up
   ```
   Or manually:
   ```bash
   docker compose up -d --build
   ```

### Verify Installation

- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Flower (Task Monitor): http://localhost:5555
- Health Check: http://localhost:8000/api/v1/health/live

## Usage Examples

### Create a Job

```bash
curl -X POST http://localhost:8000/api/v1/jobs \
  -H "X-API-Key: devapikey" \
  -H "Idempotency-Key: demo-1" \
  -H "Content-Type: application/json" \
  -d '{
    "type": "data_fetch",
    "payload": {"url": "https://example.com", "timeout": 10},
    "priority": 1,
    "max_retries": 3
  }'
```

### Get Job Status

```bash
curl -H "X-API-Key: devapikey" \
  http://localhost:8000/api/v1/jobs/{job_id}
```

### List Jobs

```bash
curl -H "X-API-Key: devapikey" \
  "http://localhost:8000/api/v1/jobs?status=SUCCEEDED&limit=10"
```

### Create a Schedule

```bash
curl -X POST http://localhost:8000/api/v1/schedules \
  -H "X-API-Key: devapikey" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Daily Report",
    "cron": "0 0 * * *",
    "task_type": "report_gen",
    "payload": {"dataset_id": "demo-123"},
    "timezone": "UTC"
  }'
```

### Cancel a Job

```bash
curl -X POST http://localhost:8000/api/v1/jobs/{job_id}/cancel \
  -H "X-API-Key: devapikey"
```

## Adding a New Task Type

1. **Define the task in `worker/tasks/`**:
   ```python
   # worker/tasks/my_task.py
   from worker.celery_app import celery_app
   from worker.tasks.base import BaseTask
   
   @celery_app.task(bind=True, base=BaseTask)
   def my_custom_task(self, job_id: str):
       # Load job from DB
       # Execute logic
       # Persist result
       pass
   ```

2. **Register the task type enum** in `api/app/models.py`:
   ```python
   class JobType(str, Enum):
       DATA_FETCH = "data_fetch"
       REPORT_GEN = "report_gen"
       CUSTOM = "custom"
       MY_TASK = "my_task"  # Add here
   ```

3. **Update task routing** in `worker/celery_app.py` if needed

## Observability

### Metrics

Prometheus metrics are available at `/metrics`:
```bash
curl http://localhost:8000/metrics
```

Key metrics:
- `jobs_created_total`: Total jobs created
- `jobs_completed_total{status=...}`: Jobs by status
- `job_duration_seconds`: Job execution time histogram
- `api_request_duration_seconds`: API latency histogram

### Logging

Structured JSON logs are emitted by all services. Logs include:
- Request IDs (propagated to Celery tasks)
- Job IDs
- Trace IDs (OpenTelemetry)

### Tracing

OpenTelemetry traces are exported (configurable via `OTEL_EXPORTER_OTLP_ENDPOINT`). Traces flow from API requests through Celery tasks.

### Flower UI

Monitor Celery tasks in real-time:
- URL: http://localhost:5555
- Shows active tasks, queues, workers, and task history

## Development

### Makefile Commands

```bash
make setup      # Create venvs and install pre-commit hooks
make dev        # Start services and tail logs
make up         # Start all services
make down       # Stop and remove volumes
make logs       # Tail logs from all services
make fmt        # Format code (ruff + black)
make lint       # Lint and type check
make test       # Run tests
make migrate    # Generate Alembic migration
make upgrade    # Apply migrations
```

### Running Tests

```bash
# All tests
make test

# API tests only
docker compose exec api pytest

# Worker tests only
docker compose exec worker pytest
```

### Code Quality

- **Linting**: `ruff`
- **Formatting**: `black`
- **Type Checking**: `mypy`
- **Pre-commit**: Runs linting and formatting on commit

## Scaling

### Horizontal Scaling

- **API**: Deploy multiple FastAPI instances behind a load balancer
- **Workers**: Scale Celery workers based on queue depth:
  ```bash
  docker compose up -d --scale worker=4
  ```

### Queue Configuration

Priority queues:
- `high`: Priority 0-1
- `default`: Priority 2-5
- `low`: Priority >5

To add task-specific queues, update `worker/celery_app.py` and route tasks accordingly.

### Kubernetes

Kubernetes manifests are provided in `k8s/`:
- Deployments for API, Worker, and Beat
- Services and ConfigMaps
- HPA (Horizontal Pod Autoscaler) for workers

See `k8s/hpa.yaml` for autoscaling configuration.

## Configuration

Key environment variables (see `.env.example`):

- `POSTGRES_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `API_KEY`: API key for authentication
- `OTEL_EXPORTER_OTLP_ENDPOINT`: OpenTelemetry collector endpoint
- `ENV`: Environment (local, staging, production)

## Production Considerations

1. **Secrets Management**: Use Kubernetes Secrets or a secrets manager (not `.env`)
2. **Database Backups**: Implement regular PostgreSQL backups
3. **Redis Persistence**: Configure Redis AOF/RDB for durability
4. **Monitoring**: Set up Prometheus and Grafana dashboards
5. **Alerting**: Configure alerts for job failures, queue depth, API errors
6. **Rate Limiting**: Adjust rate limits per environment
7. **Resource Limits**: Set appropriate CPU/memory limits in Kubernetes
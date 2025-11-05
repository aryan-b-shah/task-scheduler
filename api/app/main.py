"""FastAPI application main module."""
import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app
from prometheus_fastapi_instrumentator import Instrumentator

from app.config import settings
from app.db import close_db, init_db
from app.logging_conf import get_logger, setup_logging
from app.metrics import api_request_duration_seconds, api_requests_total
from app.otel import setup_tracing
from app.routers import health, jobs, schedules

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    setup_logging()
    setup_tracing()
    logger.info("Starting API service")

    await init_db()
    logger.info("Database initialized")

    yield

    # Shutdown
    await close_db()
    logger.info("Shutting down API service")


app = FastAPI(
    title="Task Scheduler API",
    description="Production-ready task scheduling system",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request ID middleware
@app.middleware("http")
async def add_request_id(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Add request ID to request and logs."""
    import uuid

    request_id = str(uuid.uuid4())
    request.state.request_id = request_id

    # Add to logger context
    logger.bind(request_id=request_id)

    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time

    # Record metrics
    endpoint = request.url.path
    method = request.method
    status_code = response.status_code

    api_request_duration_seconds.labels(
        method=method, endpoint=endpoint, status=status_code
    ).observe(duration)

    api_requests_total.labels(method=method, endpoint=endpoint, status=status_code).inc()

    # Add request ID to response headers
    response.headers["X-Request-ID"] = request_id

    return response


# Include routers
app.include_router(health.router, prefix="/api/v1")
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(schedules.router, prefix="/api/v1")

# Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# Instrumentator for additional metrics
Instrumentator().instrument(app).expose(app)


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {
        "service": "Task Scheduler API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health/live",
    }


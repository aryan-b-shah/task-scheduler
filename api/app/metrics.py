"""Prometheus metrics."""
from prometheus_client import Counter, Histogram

# Job metrics
jobs_created_total = Counter(
    "jobs_created_total",
    "Total number of jobs created",
    ["type", "priority"],
)

jobs_completed_total = Counter(
    "jobs_completed_total",
    "Total number of jobs completed",
    ["type", "status"],
)

job_retries_total = Counter(
    "job_retries_total",
    "Total number of job retries",
    ["type"],
)

job_duration_seconds = Histogram(
    "job_duration_seconds",
    "Job execution duration in seconds",
    ["type"],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0),
)

# API metrics
api_request_duration_seconds = Histogram(
    "api_request_duration_seconds",
    "API request duration in seconds",
    ["method", "endpoint", "status"],
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0),
)

api_requests_total = Counter(
    "api_requests_total",
    "Total number of API requests",
    ["method", "endpoint", "status"],
)


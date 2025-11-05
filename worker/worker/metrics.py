"""Prometheus metrics for worker."""
from prometheus_client import Counter, Histogram

# Job metrics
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


"""Retry utilities."""
import math
from typing import Callable, TypeVar

T = TypeVar("T")


def calculate_backoff(attempt: int, backoff_strategy: str = "exponential") -> float:
    """Calculate backoff delay in seconds.

    Args:
        attempt: Current attempt number (1-indexed)
        backoff_strategy: Backoff strategy (exponential, linear, fixed)

    Returns:
        Delay in seconds
    """
    if backoff_strategy == "exponential":
        return min(2 ** (attempt - 1), 600)  # Max 10 minutes
    elif backoff_strategy == "linear":
        return min(attempt * 5, 600)  # Max 10 minutes
    elif backoff_strategy == "fixed":
        return 5.0
    else:
        return min(2 ** (attempt - 1), 600)  # Default to exponential


def should_retry(attempt: int, max_retries: int) -> bool:
    """Check if task should be retried.

    Args:
        attempt: Current attempt number
        max_retries: Maximum number of retries

    Returns:
        True if should retry, False otherwise
    """
    return attempt <= max_retries


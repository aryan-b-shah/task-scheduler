"""Rate limiting utilities."""
import time
from collections import defaultdict
from typing import Optional

from fastapi import HTTPException, Request, status
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import settings

limiter = Limiter(key_func=get_remote_address)


def get_api_key_from_request(request: Request) -> Optional[str]:
    """Extract API key from request headers."""
    return request.headers.get("X-API-Key")


# Per-API-key rate limiting using token bucket
class TokenBucket:
    """Token bucket for rate limiting."""

    def __init__(self, rate: float, capacity: int) -> None:
        """Initialize token bucket.

        Args:
            rate: Tokens per second
            capacity: Maximum tokens
        """
        self.rate = rate
        self.capacity = capacity
        self.tokens = float(capacity)
        self.last_update = time.time()

    def consume(self, tokens: int = 1) -> bool:
        """Try to consume tokens.

        Args:
            tokens: Number of tokens to consume

        Returns:
            True if tokens were consumed, False otherwise
        """
        now = time.time()
        elapsed = now - self.last_update
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        self.last_update = now

        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False


# Per-API-key buckets
api_key_buckets: dict[str, TokenBucket] = defaultdict(
    lambda: TokenBucket(rate=settings.api_rate_limit_per_minute / 60.0, capacity=settings.api_rate_limit_per_minute)
)


def check_rate_limit(request: Request) -> None:
    """Check rate limit for API key."""
    api_key = get_api_key_from_request(request)
    if not api_key:
        return  # Will be handled by auth middleware

    bucket = api_key_buckets[api_key]
    if not bucket.consume():
        retry_after = int(60.0 / settings.api_rate_limit_per_minute)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(retry_after)},
        )


def rate_limit_dependency(request: Request) -> None:
    """Dependency for rate limiting."""
    check_rate_limit(request)


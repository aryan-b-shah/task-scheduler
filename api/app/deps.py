"""FastAPI dependencies."""
from typing import Annotated, AsyncGenerator, Optional

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.rate_limit import rate_limit_dependency
from app.security import verify_api_key

# Database dependency
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]

# Auth dependency
APIKey = Annotated[str, Depends(verify_api_key)]

# Rate limiting dependency
RateLimit = Annotated[None, Depends(rate_limit_dependency)]


def get_idempotency_key(request: Request) -> Optional[str]:
    """Extract idempotency key from request headers."""
    return request.headers.get("Idempotency-Key")


IdempotencyKey = Annotated[Optional[str], Depends(get_idempotency_key)]


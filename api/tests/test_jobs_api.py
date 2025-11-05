"""Tests for jobs API."""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

from app.config import settings
from app.db import Base
from app.main import app

# Test database URL
TEST_DB_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/scheduler_test"

# Create test engine
test_engine = create_async_engine(TEST_DB_URL, echo=False, poolclass=NullPool)
TestSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False)


@pytest.fixture
async def db_session() -> AsyncSession:
    """Create test database session."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        yield session
        await session.rollback()

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncClient:
    """Create test client."""
    async def override_get_db() -> AsyncSession:
        yield db_session

    app.dependency_overrides[app.dependency_overrides] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_job(client: AsyncClient) -> None:
    """Test creating a job."""
    response = await client.post(
        "/api/v1/jobs",
        json={
            "type": "custom",
            "payload": {"message": "test"},
            "priority": 5,
        },
        headers={"X-API-Key": "devapikey"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "custom"
    assert data["status"] == "PENDING"
    assert "id" in data


@pytest.mark.asyncio
async def test_get_job(client: AsyncClient) -> None:
    """Test getting a job."""
    # Create job
    create_response = await client.post(
        "/api/v1/jobs",
        json={
            "type": "custom",
            "payload": {"message": "test"},
        },
        headers={"X-API-Key": "devapikey"},
    )
    job_id = create_response.json()["id"]

    # Get job
    response = await client.get(
        f"/api/v1/jobs/{job_id}",
        headers={"X-API-Key": "devapikey"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == job_id
    assert data["type"] == "custom"


@pytest.mark.asyncio
async def test_list_jobs(client: AsyncClient) -> None:
    """Test listing jobs."""
    response = await client.get(
        "/api/v1/jobs",
        headers={"X-API-Key": "devapikey"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "limit" in data
    assert "offset" in data


@pytest.mark.asyncio
async def test_create_job_with_idempotency(client: AsyncClient) -> None:
    """Test creating a job with idempotency key."""
    idempotency_key = "test-idempotency-1"

    # Create first job
    response1 = await client.post(
        "/api/v1/jobs",
        json={
            "type": "custom",
            "payload": {"message": "test"},
        },
        headers={"X-API-Key": "devapikey", "Idempotency-Key": idempotency_key},
    )
    assert response1.status_code == 201
    job_id1 = response1.json()["id"]

    # Create second job with same idempotency key
    response2 = await client.post(
        "/api/v1/jobs",
        json={
            "type": "custom",
            "payload": {"message": "test"},
        },
        headers={"X-API-Key": "devapikey", "Idempotency-Key": idempotency_key},
    )
    assert response2.status_code == 201
    job_id2 = response2.json()["id"]

    # Should return same job
    assert job_id1 == job_id2


@pytest.mark.asyncio
async def test_invalid_api_key(client: AsyncClient) -> None:
    """Test invalid API key."""
    response = await client.post(
        "/api/v1/jobs",
        json={
            "type": "custom",
            "payload": {"message": "test"},
        },
        headers={"X-API-Key": "invalid"},
    )
    assert response.status_code == 401


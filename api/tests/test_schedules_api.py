"""Tests for schedules API."""
import pytest
from httpx import AsyncClient

from app.main import app
from app.tests.test_jobs_api import client  # noqa: F401


@pytest.mark.asyncio
async def test_create_schedule(client: AsyncClient) -> None:  # noqa: F811
    """Test creating a schedule."""
    response = await client.post(
        "/api/v1/schedules",
        json={
            "name": "Test Schedule",
            "cron": "0 * * * *",
            "task_type": "custom",
            "payload": {"message": "test"},
        },
        headers={"X-API-Key": "devapikey"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Schedule"
    assert data["enabled"] is True
    assert "id" in data


@pytest.mark.asyncio
async def test_list_schedules(client: AsyncClient) -> None:  # noqa: F811
    """Test listing schedules."""
    response = await client.get(
        "/api/v1/schedules",
        headers={"X-API-Key": "devapikey"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data


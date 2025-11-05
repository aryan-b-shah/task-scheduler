"""Tests for worker tasks."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from worker.tasks.data_tasks import DataFetchTask
from worker.tasks.sample_tasks import EchoTask


@pytest.mark.asyncio
async def test_echo_task() -> None:
    """Test echo task."""
    task = EchoTask()
    
    # Mock job data
    with patch("worker.tasks.sample_tasks.AsyncSessionLocal") as mock_session:
        mock_job = MagicMock()
        mock_job.id = "test-job-id"
        mock_job.payload = {"message": "Hello, World!"}
        mock_job.type.value = "custom"
        mock_job.attempts = 1
        mock_job.max_retries = 3
        mock_job.backoff = "exponential"
        
        mock_session_instance = AsyncMock()
        mock_session.return_value.__aenter__.return_value = mock_session_instance
        
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_job
        mock_session_instance.execute.return_value = mock_result
        
        # Mock check_cancel_flag
        with patch("worker.tasks.sample_tasks.check_cancel_flag", return_value=False):
            result = await task.process_job_async("test-job-id")
            assert result["echoed"] is True
            assert result["message"] == "Hello, World!"


@pytest.mark.asyncio
async def test_data_fetch_task() -> None:
    """Test data fetch task."""
    task = DataFetchTask()
    
    # Mock job data
    with patch("worker.tasks.data_tasks.AsyncSessionLocal") as mock_session:
        mock_job = MagicMock()
        mock_job.id = "test-job-id"
        mock_job.payload = {"url": "https://example.com", "timeout": 10}
        mock_job.type.value = "data_fetch"
        mock_job.attempts = 1
        mock_job.max_retries = 3
        mock_job.backoff = "exponential"
        
        mock_session_instance = AsyncMock()
        mock_session.return_value.__aenter__.return_value = mock_session_instance
        
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_job
        mock_session_instance.execute.return_value = mock_result
        
        # Mock HTTP client
        with patch("worker.tasks.data_tasks.httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.content = b"test content"
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
            
            # Mock check_cancel_flag
            with patch("worker.tasks.data_tasks.check_cancel_flag", return_value=False):
                result = await task.process_job_async("test-job-id")
                assert result["status_code"] == 200
                assert "content_length" in result
                assert "sha256" in result


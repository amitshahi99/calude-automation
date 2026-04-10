# approval_service/tests/test_webhook_client.py
import pytest
import httpx
from unittest.mock import AsyncMock, patch
from lib.webhook_client import call_webhook


SAMPLE_PAYLOAD = {
    "action": "approved",
    "actioned_by": "Bikram Thapa",
    "actioned_at": "2026-04-10T09:15:00",
    "type": "bug",
    "title": "Fix login issue",
    "metadata": {"link": "https://gitlab.com", "priority": "high", "desc": ""},
}


@pytest.mark.asyncio
async def test_calls_webhook_with_payload():
    with patch("lib.webhook_client.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(
            return_value=httpx.Response(200, json={"ok": True})
        )
        mock_client_cls.return_value = mock_client

        result = await call_webhook("https://example.com/result", SAMPLE_PAYLOAD)

        assert result is True
        mock_client.post.assert_called_once_with(
            "https://example.com/result", json=SAMPLE_PAYLOAD, timeout=10.0
        )


@pytest.mark.asyncio
async def test_returns_false_on_http_error():
    with patch("lib.webhook_client.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(
            return_value=httpx.Response(500, json={"error": "server error"})
        )
        mock_client_cls.return_value = mock_client

        result = await call_webhook("https://example.com/result", SAMPLE_PAYLOAD)
        assert result is False
        assert mock_client.post.call_count == 2


@pytest.mark.asyncio
async def test_returns_false_on_connection_error():
    with patch("lib.webhook_client.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(
            side_effect=httpx.ConnectError("Connection refused")
        )
        mock_client_cls.return_value = mock_client

        result = await call_webhook("https://example.com/result", SAMPLE_PAYLOAD)
        assert result is False
        assert mock_client.post.call_count == 2

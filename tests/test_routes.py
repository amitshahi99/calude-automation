# approval_service/tests/test_routes.py
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
from api.index import app

client = TestClient(app)

SLASH_COMMAND_PAYLOAD = {
    "type": "MESSAGE",
    "message": {
        "text": '/approve-request --type bug --title "Fix login" --priority high --webhook https://example.com/result --desc "Login broken" --link https://gitlab.com/mr/1',
        "slashCommand": {"commandId": "1"},
    },
    "user": {"displayName": "Sagar Rai", "email": "sagar@amniltech.com"},
    "space": {"name": "spaces/XXXXXX"},
}


def test_slash_command_returns_card():
    with patch("api.index.post_card_to_space", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = True
        response = client.post("/gchat/slash-command", json=SLASH_COMMAND_PAYLOAD)
    assert response.status_code == 200
    data = response.json()
    assert data.get("text") == "✅ Approval request sent to the space."
    assert mock_post.called
    call_arg = mock_post.call_args[0][0]
    assert "cardsV2" in call_arg


def test_slash_command_delivery_failure_returns_error():
    with patch("api.index.post_card_to_space", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = False
        response = client.post("/gchat/slash-command", json=SLASH_COMMAND_PAYLOAD)
    assert response.status_code == 200
    data = response.json()
    assert "❌" in data["text"]
    assert "webhook" in data["text"].lower() or "failed" in data["text"].lower()


def test_slash_command_missing_required_flag_returns_error():
    bad_payload = {
        **SLASH_COMMAND_PAYLOAD,
        "message": {
            "text": "/approve-request --type bug --title 'Fix'",  # missing --priority and --webhook
            "slashCommand": {"commandId": "1"},
        },
    }
    response = client.post("/gchat/slash-command", json=bad_payload)
    assert response.status_code == 200
    data = response.json()
    assert "text" in data
    assert "❌" in data["text"]
    assert "webhook" in data["text"].lower() or "priority" in data["text"].lower()

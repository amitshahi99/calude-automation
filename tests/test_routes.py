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


CALLBACK_PAYLOAD = {
    "type": "CARD_CLICKED",
    "action": {
        "actionMethodName": "handle_action",
        "parameters": [
            {"key": "action", "value": "approve"},
            {"key": "type", "value": "bug"},
            {"key": "title", "value": "Fix login"},
            {"key": "priority", "value": "high"},
            {"key": "desc", "value": "Login broken"},
            {"key": "link", "value": "https://gitlab.com/mr/1"},
            {"key": "webhook", "value": "https://example.com/result"},
            {"key": "requester", "value": "Sagar Rai"},
            {"key": "actioned", "value": "false"},
        ],
    },
    "user": {"displayName": "Bikram Thapa", "email": "bikram@amniltech.com"},
}


def test_callback_approve_calls_webhook_and_returns_updated_card():
    with patch("api.index.call_webhook", new_callable=AsyncMock) as mock_webhook:
        mock_webhook.return_value = True
        response = client.post("/gchat/callback", json=CALLBACK_PAYLOAD)
    assert response.status_code == 200
    data = response.json()
    # Returns updated card with action type
    assert "updateCard" in data
    assert isinstance(data["updateCard"], dict)
    mock_webhook.assert_called_once()
    call_args = mock_webhook.call_args
    assert call_args[0][0] == "https://example.com/result"
    assert call_args[0][1]["action"] == "approved"
    assert call_args[0][1]["actioned_by"] == "Bikram Thapa"


def test_callback_already_actioned_is_ignored():
    already_actioned = {
        **CALLBACK_PAYLOAD,
        "action": {
            **CALLBACK_PAYLOAD["action"],
            "parameters": [
                *[p for p in CALLBACK_PAYLOAD["action"]["parameters"] if p["key"] != "actioned"],
                {"key": "actioned", "value": "true"},
            ],
        },
    }
    with patch("api.index.call_webhook", new_callable=AsyncMock) as mock_webhook:
        response = client.post("/gchat/callback", json=already_actioned)
    assert response.status_code == 200
    mock_webhook.assert_not_called()


def test_callback_unknown_action_returns_error():
    unknown_action_payload = {
        **CALLBACK_PAYLOAD,
        "action": {
            **CALLBACK_PAYLOAD["action"],
            "parameters": [
                *[p for p in CALLBACK_PAYLOAD["action"]["parameters"] if p["key"] not in ("action", "actioned")],
                {"key": "action", "value": "unknown"},
                {"key": "actioned", "value": "false"},
            ],
        },
    }
    with patch("api.index.call_webhook", new_callable=AsyncMock) as mock_webhook:
        response = client.post("/gchat/callback", json=unknown_action_payload)
    assert response.status_code == 200
    data = response.json()
    assert "❌" in data["text"]
    mock_webhook.assert_not_called()


def test_callback_missing_actioned_key_is_processed():
    no_actioned_key = {
        **CALLBACK_PAYLOAD,
        "action": {
            **CALLBACK_PAYLOAD["action"],
            "parameters": [
                p for p in CALLBACK_PAYLOAD["action"]["parameters"] if p["key"] != "actioned"
            ],
        },
    }
    with patch("api.index.call_webhook", new_callable=AsyncMock) as mock_webhook:
        mock_webhook.return_value = True
        response = client.post("/gchat/callback", json=no_actioned_key)
    assert response.status_code == 200
    data = response.json()
    assert "updateCard" in data
    mock_webhook.assert_called_once()


def test_callback_reject_sends_rejected_in_payload():
    reject_payload = {
        **CALLBACK_PAYLOAD,
        "action": {
            **CALLBACK_PAYLOAD["action"],
            "parameters": [
                *[p for p in CALLBACK_PAYLOAD["action"]["parameters"] if p["key"] not in ("action", "actioned")],
                {"key": "action", "value": "reject"},
                {"key": "actioned", "value": "false"},
            ],
        },
    }
    with patch("api.index.call_webhook", new_callable=AsyncMock) as mock_webhook:
        mock_webhook.return_value = True
        response = client.post("/gchat/callback", json=reject_payload)
    assert response.status_code == 200
    call_args = mock_webhook.call_args
    assert call_args[0][1]["action"] == "rejected"


def test_callback_webhook_delivery_fails_card_still_updates():
    with patch("api.index.call_webhook", new_callable=AsyncMock) as mock_webhook:
        mock_webhook.return_value = False
        response = client.post("/gchat/callback", json=CALLBACK_PAYLOAD)
    assert response.status_code == 200
    data = response.json()
    assert "updateCard" in data
    assert isinstance(data["updateCard"], dict)


INTERNAL_REQUEST_PAYLOAD = {
    "type": "bug",
    "title": "Fix login issue",
    "priority": "high",
    "desc": "Login fails for MBL users",
    "link": "https://gitlab.amniltech.com/mr/1",
    "webhook_url": "https://your-system.com/result",
    "requester": "Gmail Bug Triage Bot",
    "space_name": "spaces/XXXXXX",
}


def test_internal_request_posts_card_and_returns_ok():
    with patch("api.index.post_card_to_space", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = True
        response = client.post("/internal/request", json=INTERNAL_REQUEST_PAYLOAD)
    assert response.status_code == 200
    data = response.json()
    assert data.get("status") == "ok"
    assert data.get("title") == "Fix login issue"
    mock_post.assert_called_once()


def test_internal_request_missing_required_field_returns_400():
    bad_payload = {**INTERNAL_REQUEST_PAYLOAD}
    del bad_payload["webhook_url"]
    response = client.post("/internal/request", json=bad_payload)
    assert response.status_code == 400
    data = response.json()
    assert "error" in data
    assert "webhook_url" in data["error"]


def test_internal_request_delivery_failure_returns_502():
    with patch("api.index.post_card_to_space", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = False
        response = client.post("/internal/request", json=INTERNAL_REQUEST_PAYLOAD)
    assert response.status_code == 502
    data = response.json()
    assert "error" in data

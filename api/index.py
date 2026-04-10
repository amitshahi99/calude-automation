# approval_service/api/index.py
import os
from datetime import datetime

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from lib.card_builder import build_actioned_card, build_pending_card
from lib.flag_parser import FlagParseError, parse_flags
from lib.webhook_client import call_webhook

load_dotenv()

app = FastAPI()

GCHAT_WEBHOOK = os.getenv("GCHAT_WEBHOOK", "")


async def post_card_to_space(card: dict) -> bool:
    """Post a card to the Google Chat space via incoming webhook."""
    if not GCHAT_WEBHOOK:
        print("[post_card] GCHAT_WEBHOOK not set")
        return False
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(GCHAT_WEBHOOK, json=card, timeout=10.0)
            return response.status_code < 400
    except httpx.HTTPError as e:
        print(f"[post_card] Error posting card: {e}")
        return False


@app.post("/gchat/slash-command")
async def slash_command(request: Request):
    body = await request.json()
    message_text = body.get("message", {}).get("text", "")
    requester = body.get("user", {}).get("displayName", "Unknown")

    try:
        flags = parse_flags(message_text)
    except FlagParseError as e:
        return JSONResponse({
            "text": (
                f"❌ {str(e)}\n\n"
                "Usage:\n"
                "`/approve-request --type bug --title \"Title\" --priority high "
                "--webhook https://your-system.com/result`\n\n"
                "Optional: `--desc \"Description\"` `--link https://gitlab.com/...`"
            )
        })

    card = build_pending_card(flags=flags, requester=requester)
    sent = await post_card_to_space(card)
    if not sent:
        return JSONResponse({"text": "❌ Failed to post approval card. Please check the webhook configuration."})
    return JSONResponse({"text": "✅ Approval request sent to the space."})


@app.post("/gchat/callback")
async def callback(request: Request):
    body = await request.json()

    if body.get("type") != "CARD_CLICKED":
        return JSONResponse({"text": "ok"})

    params_list = body.get("action", {}).get("parameters", [])
    params = {p["key"]: p["value"] for p in params_list}

    # Ignore already-actioned clicks
    if params.get("actioned") == "true":
        return JSONResponse({"text": "Already actioned."})

    action = params.get("action", "")
    if action not in ("approve", "reject"):
        return JSONResponse({"text": f"❌ Unknown action: '{action}'. Expected 'approve' or 'reject'."})

    actioned_by = body.get("user", {}).get("displayName", "Unknown")
    actioned_at = datetime.utcnow().isoformat()

    flags = {
        "type": params.get("type", "other"),
        "title": params.get("title", ""),
        "priority": params.get("priority", "normal"),
        "desc": params.get("desc", ""),
        "link": params.get("link", ""),
        "webhook": params.get("webhook", ""),
    }
    requester = params.get("requester", "Unknown")
    webhook_url = params.get("webhook", "")

    # Build webhook payload
    webhook_payload = {
        "action": "approved" if action == "approve" else "rejected",
        "actioned_by": actioned_by,
        "actioned_at": actioned_at,
        "type": flags["type"],
        "title": flags["title"],
        "metadata": {
            "link": flags["link"],
            "priority": flags["priority"],
            "desc": flags["desc"],
        },
    }

    # Call requester's webhook
    if webhook_url:
        delivered = await call_webhook(webhook_url, webhook_payload)
        if not delivered:
            print(f"[callback] Webhook delivery failed for {webhook_url}")

    # Return updated card — Google Chat updates it in place
    updated_card = build_actioned_card(
        flags=flags,
        requester=requester,
        action=action,
        actioned_by=actioned_by,
        actioned_at=actioned_at,
    )

    return JSONResponse({
        "updateCard": updated_card["cardsV2"][0]["card"]
    })


@app.post("/internal/request")
async def internal_request(request: Request):
    body = await request.json()

    required = ["type", "title", "priority", "webhook_url", "requester"]
    for field in required:
        if not body.get(field):
            return JSONResponse(
                {"error": f"Missing required field: {field}"}, status_code=400
            )

    flags = {
        "type": body["type"],
        "title": body["title"],
        "priority": body["priority"],
        "desc": body.get("desc", ""),
        "link": body.get("link", ""),
        "webhook": body["webhook_url"],
    }

    card = build_pending_card(flags=flags, requester=body["requester"])
    sent = await post_card_to_space(card)
    if not sent:
        return JSONResponse(
            {"error": "Failed to post approval card to Google Chat. Check GCHAT_WEBHOOK configuration."},
            status_code=502,
        )

    return JSONResponse({"status": "ok", "title": body["title"]})

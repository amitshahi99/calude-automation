# approval_service/api/index.py
import os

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
    return JSONResponse({"text": "ok"})


@app.post("/internal/request")
async def internal_request(request: Request):
    return JSONResponse({"text": "ok"})

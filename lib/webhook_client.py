# approval_service/lib/webhook_client.py
import httpx
from typing import Dict, Any
import asyncio


async def call_webhook(url: str, payload: Dict[str, Any]) -> bool:
    """POST payload to webhook URL. Returns True on success, False on failure.
    Retries once after 3 seconds on failure.

    Note: worst-case latency is (timeout * 2) + sleep = ~23s. Ensure the
    calling Vercel function is on a plan with sufficient execution timeout
    (Pro tier: 60s; Hobby tier: 10s — hobby callers should not rely on retry).
    """
    for attempt in range(2):
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, timeout=10.0)
                if response.status_code < 400:
                    return True
                print(f"[webhook] Attempt {attempt + 1} failed: HTTP {response.status_code}")
        except httpx.HTTPError as e:
            print(f"[webhook] Attempt {attempt + 1} error: {e}")

        if attempt == 0:
            await asyncio.sleep(3)

    return False

import os
import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="ET Hub")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")


class VerifyRequest(BaseModel):
    provider: str
    reference: str
    device_id: str


@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <html>
      <body style="font-family:sans-serif;padding:24px;">
        <h2>ET Hub — 500 Members Platform</h2>
        <p><b>Data Saver:</b> 360p low-data mode (up to 50MB only with your explicit consent).</p>
        <p><b>Forex Disclaimer:</b> Educational content only — not financial advice.</p>
        <ul>
          <li>Amharic-translated movies</li>
          <li>Video editing templates</li>
          <li>Forex education &amp; Unique ID (ET-PRO-XXXXX)</li>
        </ul>
      </body>
    </html>
    """


@app.post("/api/verify")
def verify(req: VerifyRequest):
    return {
        "ok": True,
        "provider": req.provider,
        "reference": req.reference,
        "member_id": "ET-PRO-00001",
        "device_locked": True,
    }


@app.post("/webhook")
async def telegram_webhook(update: dict):
    message = update.get("message") or update.get("edited_message")
    if not message or not BOT_TOKEN:
        return {"ok": True}

    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()

    if text == "/start":
        reply = (
            "እንኳን ወደ ET Hub በደህና መጡ!\n"
            "ድረ-ገጽ: https://et-hub.onrender.com\n"
            "360p Data Saver & Forex Education (ለትምህርት ብቻ)።"
        )
    else:
        reply = "ለመጀመር /start ይላኩ ወይም https://et-hub.onrender.com ይጎብኙ።"

    async with httpx.AsyncClient(timeout=10) as client:
        await client.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": reply},
        )
    return {"ok": True}

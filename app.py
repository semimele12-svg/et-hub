import os
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="ET Hub")

class VerifyRequest(BaseModel):
    provider: str
    reference: str
    device_id: str

@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <html>
      <body style="font-family:sans-serif;max-width:600px;margin:24px auto;padding:16px;">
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
        "status": "pending_review",
        "member_id": "ET-PRO-00001",
        "provider": req.provider,
        "device_locked": True,
        "bot_configured": bool(os.getenv("BOT_TOKEN")),
    }

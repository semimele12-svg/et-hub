import os
import httpx
from fastapi import FastAPI, Request

app = FastAPI()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"


async def send_message(chat_id: int, text: str, reply_markup: dict | None = None):
    if not BOT_TOKEN:
        return
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(f"{TELEGRAM_API}/sendMessage", json=payload)
            resp.raise_for_status()
    except Exception as exc:
        print(f"send_message error: {exc}")


async def answer_callback(callback_query_id: str, text: str = ""):
    if not BOT_TOKEN:
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                f"{TELEGRAM_API}/answerCallbackQuery",
                json={"callback_query_id": callback_query_id, "text": text},
            )
    except Exception as exc:
        print(f"answer_callback error: {exc}")


def main_menu_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [
                {"text": "🎬 Movies", "callback_data": "movies"},
                {"text": "📈 Forex", "callback_data": "forex"},
            ],
            [
                {"text": "ℹ️ Help", "callback_data": "help"},
            ],
        ]
    }


@app.get("/")
async def home():
    return {"status": "ok", "bot": "@et_hub_500_bot"}


@app.post("/webhook")
async def webhook(request: Request):
    try:
        data = await request.json()
    except Exception:
        return {"ok": True}

    callback = data.get("callback_query")
    if callback:
        cb_id = callback["id"]
        cb_data = callback.get("data", "")
        chat_id = callback["message"]["chat"]["id"]
        await answer_callback(cb_id)

        if cb_data == "movies":
            await send_message(
                chat_id,
                "🎬 ET Hub Movies:\nአዳዲስ ፊልሞች እና ምክሮች በቅርቡ ይታከላሉ።",
                reply_markup=main_menu_keyboard(),
            )
        elif cb_data == "forex":
            await send_message(
                chat_id,
                "📈 ET Hub Forex:\nየገበያ መረጃ እና ትንታኔ ክፍል (ለትምህርት ዓላማ ብቻ)።",
                reply_markup=main_menu_keyboard(),
            )
        else:
            await send_message(
                chat_id,
                "ℹ️ ትዕዛዞች:\n/start - ዋና ምናሌ\n/help - እገዛ",
                reply_markup=main_menu_keyboard(),
            )
        return {"ok": True}

    message = data.get("message") or data.get("edited_message")
    if not message:
        return {"ok": True}

    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()

    if text == "/start":
        await send_message(
            chat_id,
            "እንኳን ወደ ET Hub Movies & Forex በደህና መጡ! ከታች ያሉትን ቁልፎች ይምረጡ፦",
            reply_markup=main_menu_keyboard(),
        )
    elif text == "/help":
        await send_message(
            chat_id,
            "ℹ️ የቦቱ አጠቃቀም:\n• /start - ዋና ምናሌ ክፈት\n• /help - ይህንን እገዛ አሳይ\n• ቁልፎችን በመጫን Movies ወይም Forex ምረጥ።",
            reply_markup=main_menu_keyboard(),
        )
    else:
        await send_message(
            chat_id,
            f"መልዕክትዎ ደርሶናል፦ {text}\nለምናሌ /start ይላኩ።",
            reply_markup=main_menu_keyboard(),
        )

    return {"ok": True}



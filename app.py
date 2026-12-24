import os
import httpx
from fastapi import FastAPI, Request

app = FastAPI()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

# የቻናሎች እና የVIP ኮርስ የግል ሊንኮች
MOVIES_CHANNEL_URL = "https://t.me/et_hub_movies"
FOREX_CHANNEL_URL = "https://t.me/et_hub_forex"
COURSE_INVITE_URL = "https://t.me/+YOUR_PRIVATE_COURSE_INVITE"
SUPPORT_CONTACT_URL = "https://t.me/et_hub_support"

# የክፍያ እና የድጋፍ መረጃ
TELEBIRR_PHONE = "0904939135"
PAYMENT_INFO_TEXT = (
    "🎓 ET Hub Forex Course (VIP)\n"
    "• ይዘት: Market Structure, Price Action, Risk Management\n"
    "• Telebirr: 0904939135 (ሌሎች የክፍያ አማራጮች ካሉ በድጋፍ ቡድን ያረጋግጡ)\n\n"
    "📸 የክፍያ ማረጋገጫ አቀራረብ:\n"
    "1. ክፍያውን ከፈጸሙ በኋላ የክፍያ ስክሪንሾት (Photo) በዚህ ቻት ይላኩ።\n"
    "2. ከፈለጉ ከፎቶው ጋር Transaction Ref / ጽሑፍ ያክሉ።\n"
    "3. የድጋፍ ቡድን (Support Team) ማረጋገጫውን ሲያጸድቅ የኮርሱ ሊንክ ይደርስዎታል።"
)

SUPPORT_TEXT = (
    "🛠️ ET Hub Support Team (የድጋፍ ቡድን)\n"
    "• ስክሪንሾት ወይም የክፍያ ጥያቄ ካለ በዚህ ቦት ቀጥታ ፎቶ/ጽሑፍ ይላኩ።\n"
    "• Telebirr: 0904939135\n"
    "• ማረጋገጫ ሲጠናቀቅ የVIP ኮርስ መዳረሻ በራሱ ይላካል።"
)

MOVIES_LIST_TEXT = (
    "🎬 የተመረጡ የፊልም ዝርዝሮች (ET Hub):\n"
    "1. Action & Thriller — ከፍተኛ ውጥረት ያላቸው ምርጫዎች\n"
    "2. History & Documentary — ታሪካዊ ክስተቶች እና የዓለም ባህሎች\n"
    "3. Drama & Series — ለቤተሰብ እና ለዕረፍት የሚመቹ"
)

FOREX_BASICS_TEXT = (
    "📈 የፎረክስ መሠረታዊ ማስታወሻ (ለትምህርት ብቻ):\n"
    "• Market Structure: የገበያውን አቅጣጫ መረዳት\n"
    "• Risk Management: የኪሳራ ገደብ መጠበቅ\n"
    "• Discipline: በዕቅድ መስራት\n\n"
    "⚠️ ይህ መረጃ የግብይት ምክር ወይም ሲግናል አይደለም።"
)

pending_users: set[int] = set()
approved_users: set[int] = set()


async def send_message(chat_id: int | str, text: str, reply_markup: dict | None = None):
    if not BOT_TOKEN:
        return
    payload = {
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(f"{TELEGRAM_API}/sendMessage", json=payload)
            resp.raise_for_status()
    except Exception as exc:
        print(f"send_message error: {exc}")


async def send_photo(
    chat_id: int | str,
    photo_file_id: str,
    caption: str = "",
    reply_markup: dict | None = None,
):
    if not BOT_TOKEN:
        return
    payload = {
        "chat_id": chat_id,
        "photo": photo_file_id,
        "caption": caption,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(f"{TELEGRAM_API}/sendPhoto", json=payload)
            resp.raise_for_status()
    except Exception as exc:
        print(f"send_photo error: {exc}")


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
                {"text": "🎓 VIP Forex Course", "callback_data": "course"},
            ],
            [
                {"text": "🛠️ Support Team", "callback_data": "support"},
                {"text": "ℹ️ Help", "callback_data": "help"},
            ],
        ]
    }


def movies_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "📋 የፊልም ዝርዝር እይ", "callback_data": "movies_list"}],
            [{"text": "📺 የፊልም ቻናል ክፈት", "url": MOVIES_CHANNEL_URL}],
            [{"text": "⬅️ ወደ ዋና ምናሌ", "callback_data": "back_main"}],
        ]
    }


def forex_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "📚 መሠረታዊ ትምህርት እይ", "callback_data": "forex_basics"}],
            [{"text": "📊 የትምህርት ቻናል ክፈት", "url": FOREX_CHANNEL_URL}],
            [{"text": "🎓 VIP ኮርስ ይመልከቱ", "callback_data": "course"}],
            [{"text": "⬅️ ወደ ዋና ምናሌ", "callback_data": "back_main"}],
        ]
    }


def support_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "💬 የድጋፍ ቻናል/አካውንት", "url": SUPPORT_CONTACT_URL}],
            [{"text": "⬅️ ወደ ዋና ምናሌ", "callback_data": "back_main"}],
        ]
    }


def back_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "⬅️ ወደ ዋና ምናሌ", "callback_data": "back_main"}],
        ]
    }


def admin_approve_keyboard(user_id: int) -> dict:
    return {
        "inline_keyboard": [
            [
                {"text": "✅ አጽድቅ", "callback_data": f"approve:{user_id}"},
                {"text": "❌ ውድቅ አድርግ", "callback_data": f"reject:{user_id}"},
            ]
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
        from_user = callback.get("from", {})
        actor_id = from_user.get("id")
        chat_id = callback["message"]["chat"]["id"]
        await answer_callback(cb_id)

        if cb_data.startswith("approve:") or cb_data.startswith("reject:"):
            if str(actor_id) != ADMIN_CHAT_ID:
                await send_message(chat_id, "ይህንን ቁልፍ መጠቀም የሚችለው አስተዳዳሪው ብቻ ነው።")
                return {"ok": True}

            action, target_str

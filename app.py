import os
import httpx
from fastapi import FastAPI, Request

app = FastAPI()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

MOVIES_CHANNEL_URL = "https://t.me/et_hub_movies"
FOREX_CHANNEL_URL = "https://t.me/et_hub_forex"
COURSE_INVITE_URL = "https://t.me/+YOUR_PRIVATE_COURSE_INVITE"

# የክፍያ መረጃ (የራስህን ትክክለኛ ዝርዝር አስገባ)
PAYMENT_INFO_TEXT = (
    "🎓 ET Hub Forex Course (VIP)\n"
    "• ይዘት: Market Structure, Price Action, Risk Management\n"
    "• ክፍያ: [ዋጋ እና የክፍያ መንገድ እዚህ አስገባ]\n\n"
    "ከከፈሉ በኋላ የክፍያ ማረጋገጫ/መለያ ቁጥር (Ref) በዚህ ቻት ይላኩ።\n"
    "ማረጋገጫው ሲረጋገጥ የኮርሱ መዳረሻ ይላክልዎታል።"
)

# በዚህ session ውስጥ የጠየቁ ተጠቃሚዎችን ለመከታተል (ለቋሚ ማከማቻ DB/Sheet ይጠቀሙ)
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
                {"text": "🎓 Forex Course (VIP)", "callback_data": "course"},
            ],
            [
                {"text": "ℹ️ Help", "callback_data": "help"},
            ],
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
                {"text": "✅ አጽድቅ (Approve)", "callback_data": f"approve:{user_id}"},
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

            action, target_str = cb_data.split(":", 1)
            target_id = int(target_str)
            pending_users.discard(target_id)

            if action == "approve":
                approved_users.add(target_id)
                await send_message(
                    target_id,
                    f"🎉 ክፍያዎ ተረጋግጧል! የForex ኮርስ መዳረሻ:\n{COURSE_INVITE_URL}",
                )
                await send_message(chat_id, f"✅ ተጠቃሚ {target_id} ጸድቋል።")
            else:
                await send_message(
                    target_id,
                    "❌ የክፍያ ማረጋገጫዎ አልተሳካም። እባክዎ ትክክለኛ መረጃ ይላኩ ወይም እንደገና ይሞክሩ።",
                )
                await send_message(chat_id, f"❌ ተጠቃሚ {target_id} ተቀባይነት አላገኘም።")
            return {"ok": True}

        if cb_data == "movies":
            await send_message(
                chat_id,
                f"🎬 ET Hub Movies:\nቻናል: {MOVIES_CHANNEL_URL}",
                reply_markup=back_keyboard(),
            )
        elif cb_data == "forex":
            await send_message(
                chat_id,
                f"📈 ET Hub Forex:\nየትምህርት ቻናል: {FOREX_CHANNEL_URL}",
                reply_markup=back_keyboard(),
            )
        elif cb_data == "course":
            if chat_id in approved_users:
                await send_message(
                    chat_id,
                    f"✅ ቀድሞ ተረጋግጠዋል። የኮርሱ ሊንክ:\n{COURSE_INVITE_URL}",
                    reply_markup=back_keyboard(),
                )
            else:
                pending_users.add(chat_id)
                await send_message(chat_id, PAYMENT_INFO_TEXT, reply_markup=back_keyboard())
        elif cb_data == "help":
            await send_message(
                chat_id,
                "ℹ️ ትዕዛዞች:\n/start - ዋና ምናሌ\n/help - እገዛ\nለVIP ኮርስ ቁልፉን ተጭነው የክፍያ ማረጋገጫ ይላኩ።",
                reply_markup=back_keyboard(),
            )
        else:
            await send_message(
                chat_id,
                "እንኳን ወደ ET Hub Movies & Forex በደህና መጡ!",
                reply_markup=main_menu_keyboard(),
            )
        return {"ok": True}

    message = data.get("message") or data.get("edited_message")
    if not message:
        return {"ok": True}

    chat_id = message["chat"]["id"]
    username = message.get("from", {}).get("username") or "no_username"
    text = (message.get("text") or "").strip()

    if text == "/start":
        await send_message(
            chat_id,
            "እንኳን ወደ ET Hub Movies & Forex በደህና መጡ! ከታች ይምረጡ፦",
            reply_markup=main_menu_keyboard(),
        )
    elif text == "/help":
        await send_message(
            chat_id,
            "ℹ️ /start - ዋና ምናሌ\n/help - እገዛ",
            reply_markup=back_keyboard(),
        )
    else:
        if chat_id in pending_




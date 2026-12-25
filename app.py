import logging
import os
from typing import Dict, Any

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("et-hub-bot")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()

TELEBIRR_PHONE = "0904939135"
SUPPORT_PHONE = "0709015359"
COURSE_PRICE_ETB = "1,000"

COURSE_INVITE_URL = os.getenv("COURSE_INVITE_URL", "https://t.me/+REPLACE_VIP_COURSE_LINK").strip()
FOREX_CHANNEL_URL = os.getenv("FOREX_CHANNEL_URL", "https://t.me/+REPLACE_FOREX_CHANNEL_LINK").strip()
SUPPORT_URL = os.getenv("SUPPORT_URL", "https://t.me/et_hub_support").strip()

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}" if BOT_TOKEN else ""

# In-memory state (resets on restart)
pending_users: Dict[int, Dict[str, Any]] = {}
approved_users: set[int] = set()

app = FastAPI(title="ET Hub Forex VIP Bot")


@app.get("/")
async def home_get():
    return {"status": "ok", "service": "et-hub-forex-vip"}


@app.head("/")
async def home_head():
    return {"status": "ok"}


def main_menu_keyboard() -> Dict[str, Any]:
    return {
        "keyboard": [
            [{"text": "💎 Forex VIP Course (1,000 ETB)"}],
            [{"text": "📊 Free Forex Channel"}, {"text": "📞 Support Team"}],
            [{"text": "ℹ️ How It Works"}],
        ],
        "resize_keyboard": True,
        "input_field_placeholder": "ምርጫዎን ይምረጡ...",
    }


def vip_menu_keyboard() -> Dict[str, Any]:
    return {
        "inline_keyboard": [
            [{"text": "💳 Pay via Telebirr (1,000 ETB)", "callback_data": "vip_pay"}],
            [{"text": "📞 Support (0709015359)", "url": SUPPORT_URL}],
        ]
    }


def admin_decision_keyboard(user_id: int) -> Dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                {"text": "✅ አጽድቅ (Approve)", "callback_data": f"approve:{user_id}"},
                {"text": "❌ ውድቅ አድርግ (Reject)", "callback_data": f"reject:{user_id}"},
            ]
        ]
    }


async def tg_post(method: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    if not TELEGRAM_API:
        logger.error("BOT_TOKEN is missing.")
        return {"ok": False, "error": "missing_token"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(f"{TELEGRAM_API}/{method}", json=payload)
        data = resp.json()
        if not data.get("ok"):
            logger.error("Telegram API %s failed: %s", method, data)
        return data


async def send_message(
    chat_id: int | str,
    text: str,
    reply_markup: Dict[str, Any] | None = None,
    disable_web_page_preview: bool = True,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": disable_web_page_preview,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return await tg_post("sendMessage", payload)


async def forward_photo(
    chat_id: int | str,
    photo_file_id: str,
    caption: str,
    reply_markup: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "photo": photo_file_id,
        "caption": caption,
        "parse_mode": "HTML",
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return await tg_post("sendPhoto", payload)


async def answer_callback(callback_query_id: str, text: str = "", show_alert: bool = False) -> None:
    await tg_post(
        "answerCallbackQuery",
        {
            "callback_query_id": callback_query_id,
            "text": text,
            "show_alert": show_alert,
        },
    )


def format_welcome(first_name: str) -> str:
    return (
        f"✨ <b>ET HUB FOREX VIP</b> ✨\n"
        f"ሰላም <b>{first_name}</b>! እንኳን ወደ <b>Forex VIP Course</b> በደህና መጡ።\n\n"
        f"<blockquote>"
        f"📌 አገልግሎት: <b>Forex VIP Course ብቻ</b>\n"
        f"💰 ክፍያ: <b>{COURSE_PRICE_ETB} ብር</b>\n"
        f"📲 Telebirr: <code>{TELEBIRR_PHONE}</code>\n"
        f"📞 Support: <code>{SUPPORT_PHONE}</code>"
        f"</blockquote>\n\n"
        f"ክፍያዎ ሲረጋገጥ የግል የVIP ኮርስ ሊንክ ወዲያው ይደርስዎታል።"
    )


def format_vip_details() -> str:
    return (
        f"💎 <b>ET HUB FOREX VIP COURSE</b>\n\n"
        f"<blockquote>"
        f"• Market Structure &amp; Price Action\n"
        f"• Risk Management &amp; Trade Execution\n"
        f"• 💵 ክፍያ: <b>{COURSE_PRICE_ETB} ብር</b>\n"
        f"• 📲 Telebirr: <code>{TELEBIRR_PHONE}</code>\n"
        f"• 📞 Support Team: <code>{SUPPORT_PHONE}</code>"
        f"</blockquote>\n\n"
        f"1️⃣ <b>{COURSE_PRICE_ETB} ብር</b> በTelebirr (<code>{TELEBIRR_PHONE}</code>) ይላኩ።\n"
        f"2️⃣ የክፍያ ስክሪንሾት (Photo) እዚህ ቻት ላይ ይላኩ።\n"
        f"3️⃣ ማረጋገጫ ሲሰጥ የVIP ኮርስ ሊንክ ይደርስዎታል።"
    )


@app.post("/webhook")
async def telegram_webhook(request: Request):
    update = await request.json()

    if "callback_query" in update:
        cb = update["callback_query"]
        cb_id = cb["id"]
        data = cb.get("data", "")
        from_user = cb.get("from", {})
        actor_id = from_user.get("id")
        chat_id = cb["message"]["chat"]["id"]

        if data == "vip_pay":
            await answer_callback(cb_id, "የክፍያ መመሪያ ተልኳል")
            await send_message(chat_id, format_vip_details())
            return JSONResponse({"ok": True})

        if data.startswith("approve:") or data.startswith("reject:"):
            if str(actor_id) != ADMIN_CHAT_ID:
                await answer_callback(cb_id, "ይህን ማጽደቅ የሚችለው አስተዳዳሪ ብቻ ነው።", show_alert=True)
                return JSONResponse({"ok": True})

            action, target_str = data.split(":", 1)
            target_id = int(target_str)

            if action == "approve":
                approved_users.add(target_id)
                pending_users.pop(target_id, None)
                await answer_callback(cb_id, "ጸድቋል ✅")
                await send_message(
                    chat_id,
                    f"✅ ተጠቃሚ <code>{target_id}</code> ጸድቆ የVIP ሊንክ ተልኮለታል።",
                )
                await send_message(
                    target_id,
                    f"🎉 <b>ክፍያዎ ተረጋግጧል!</b>\n\n"
                    f"<blockquote>"
                    f"🔗 የVIP Forex Course ሊንክ:\n"
                    f"<a href=\"{COURSE_INVITE_URL}\">እዚህ በመጫን ይግቡ</a>"
                    f"</blockquote>\n"
                    f"📞 Support: <code>{SUPPORT_PHONE}</code>",
                )
            else:
                pending_users.pop(target_id, None)
                await answer_callback(cb_id, "ተቀባይነት አላገኘም ❌")
                await send_message(
                    chat_id,
                    f"❌ ተጠቃሚ <code>{target_id}</code> ውድቅ ተደርጓል።",
                )
                await send_message(
                    target_id,
                    f"❌ <b>የክፍያ ማረጋገጫዎ አልተሳካም።</b>\n"
                    f"እባክዎ ግልጽ ስክሪንሾት እንደገና ይላኩ ወይም Support ያነጋግሩ: <code>{SUPPORT_PHONE}</code>",
                )
            return JSONResponse({"ok": True})

    message = update.get("message")
    if not message:
        return JSONResponse({"ok": True})

    chat_id = message["chat"]["id"]
    user = message.get("from", {})
    user_id = user.get("id")
    first_name = user.get("first_name", "Member")
    username = user.get("username")
    username_text = f"@{username}" if username else "No username"

    # Handle payment screenshot photo
    photos = message.get("photo")
    if photos:
        best_photo = photos[-1]["file_id"]
        caption_user = message.get("caption", "")
        pending_users[user_id] = {"username": username_text, "caption": caption_user}

        await send_message(
            chat_id,
            f"⏳ <b>የክፍያ ስክሪንሾትዎ ደርሶናል።</b>\n"
            f"የድጋፍ ቡድን (<code>{SUPPORT_PHONE}</code>) ሲያረጋግጥ የVIP ኮርስ ሊንክ ይደርስዎታል።",
            reply_markup=main_menu_keyboard(),
        )

        admin_caption = (
            f"🔔 <b>አዲስ የVIP ክፍያ ማረጋገጫ</b>\n\n"
            f"<blockquote>"
            f"👤 ስም: <b>{first_name}</b> ({username_text})\n"
            f"🆔 User ID: <code>{user_id}</code>\n"
            f"💰 ክፍያ: <b>{COURSE_PRICE_ETB} ብር</b>\n"
            f"📝 ማስታወሻ: {caption_user or 'የለም'}"
            f"</blockquote>"
        )

        if ADMIN_CHAT_ID:
            await forward_photo(
                ADMIN_CHAT_ID,
                best_photo,
                admin_caption,
                reply_markup=admin_decision_keyboard(user_id),
            )
        else:
            logger.warning("ADMIN_CHAT_ID is not set; cannot route approval buttons.")
            await send_message(
                chat_id,
                f"⚠️ ማሳሰቢያ: የአስተዳዳሪ ID ስላልተዋቀረ Support ያነጋግሩ: <code>{SUPPORT_PHONE}</code>",
            )
        return JSONResponse({"ok": True})

    text = (message.get("text") or "").strip()

    if text in ("/start", "⬅️ ወደ ዋና ምናሌ"):
        await send_message(chat_id, format_welcome(first_name), reply_markup=main_menu_keyboard())
    elif text in ("💎 Forex VIP Course (1,000 ETB)", "/vip"):
        await send_message(chat_id, format_vip_details(), reply_markup=vip_menu_keyboard())
    elif text == "📊 Free Forex Channel":
        await send_message(
            chat_id,
            f"📊 <b>Free Forex Channel</b>\n"
            f"<a href=\"{FOREX_CHANNEL_URL}\">ቻናሉን ይቀላቀሉ</a>",
            reply_markup=main_menu_keyboard(),
        )
    elif text == "📞 Support Team":
        await send_message(
            chat_id,
            f"📞 <b>Support Team</b>\n"
            f"<blockquote>"
            f"ስልክ / መገናኛ: <code>{SUPPORT_PHONE}</code>\n"
            f"Telebirr: <code>{TELEBIRR_PHONE}</code>"
            f"</blockquote>\n"
            f"<a href=\"{SUPPORT_URL}\">ቀጥታ Support ክፈት</a>",
            reply_markup=main_menu_keyboard(),
        )
    elif text == "ℹ️ How It Works":
        await send_message(
            chat_id,
            f"ℹ️ <b>የአሰራር ቅደም ተከተል</b>\n"
            f"1. <b>Forex VIP Course</b> ክፍያ <b>{COURSE_PRICE_ETB} ብር</b> በTelebirr (<code>{TELEBIRR_PHONE}</code>) ይክፈሉ።\n"
            f"2. ስክሪንሾት በዚህ ቻት ይላኩ።\n"
            f"3. ሲረጋገጥ የVIP ሊንክ ይደርስዎታል።\n"
            f"4. ጥያቄ ካለዎት: <code>{SUPPORT_PHONE}</code>",
            reply_markup=main_menu_keyboard(),
        )
    else:
        await send_message(
            chat_id,
            f"✨ እባክዎ ከታች ካለው ምናሌ ይምረጡ ወይም የክፍያ ስክሪንሾት ይላኩ።\n"
            f"📞 Support: <code>{SUPPORT_PHONE}</code>",
            reply_markup=main_menu_keyboard(),
        )

    return JSONResponse({"ok": True})

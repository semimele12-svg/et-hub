import json
import os
import telebot
from telebot import types
from google import genai

# ከRender Environment የሚነበቡ ቁልፎች (በኮድ ውስጥ አትቀይር)
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
ADMIN_CHAT_ID = int(os.environ.get("ADMIN_CHAT_ID", "0"))

if not TELEGRAM_TOKEN or not GEMINI_API_KEY:
    raise ValueError("TELEGRAM_TOKEN ወይም GEMINI_API_KEY በRender Environment ውስጥ አልተሞላም።")

bot = telebot.TeleBot(TELEGRAM_TOKEN)
client = genai.Client(api_key=GEMINI_API_KEY)

STORE_CONTACT = "0954115969"
STORE_LOCATION = "ልደታ ከከፍተኛው ፍ/ቤት ፊት ለፊት ፖስት የገበያ ማዕከል 1ኛ ፎቅ ሱቅ ቁ 120B"
STORE_CHANNEL = "@labanaattire"
PRODUCTS_FILE = "products.json"

DEFAULT_PRODUCTS = {
    "olive_khaki_pants": {
        "category": "pants",
        "title": "Olive-Khaki Pants (ሱሪ)",
        "price": "6,000 ብር",
        "sizes": "30 - 38",
        "status": "available",
        "photos": ["1000060618.jpg", "1000060619.jpg"],
        "note": "ከነተራ / ዝርዝር ዲዛይን በፎቶ",
    },
    "pastel_pink_polo": {
        "category": "shirts",
        "title": "Pastel Pink - Linen Weave POLO Shirt (Made in Turkey)",
        "price": "7,000 ብር",
        "sizes": "S - 2XL",
        "status": "available",
        "photos": ["1000060620.jpg"],
        "note": "ሸሚዝ / ፖሎ",
    },
    "quarter_zip": {
        "category": "quarter_zip",
        "title": "Ribbed Cable-Knit Quarter Zips (Made in Turkey)",
        "price": "በ@labanaattires ይጠይቁ",
        "sizes": "S - 2XL (Black & White)",
        "status": "available",
        "photos": ["1000060621.jpg"],
        "note": "NEW DROP",
    },
    "mule_loafers": {
        "category": "shoes",
        "title": "Slip-on Mule Loafers (ጫማ)",
        "price": "በ@labanaattires ይጠይቁ",
        "sizes": "ለማረጋገጥ ይጠይቁ",
        "status": "available",
        "photos": ["1000060622.jpg", "1000060623.jpg"],
        "note": "ጫማ",
    },
}

user_orders = {}

def load_products():
    if not os.path.exists(PRODUCTS_FILE):
        save_products(DEFAULT_PRODUCTS)
    with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_products(data):
    with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def send_product(chat_id, key):
    products = load_products()
    item = products.get(key)
    if not item:
        bot.send_message(chat_id, "ምርቱ አልተገኘም።")
        return

    status_label = "✅ አለ (Available)" if item["status"] == "available" else "❌ ተሸጧል (Sold)"
    caption = (
        f"🆕 {item['title']}\n"
        f"🛍 ዋጋ: {item['price']}\n"
        f"📏 ሳይዝ/ዝርዝር: {item['sizes']}\n"
        f"📌 ሁኔታ: {status_label}\n"
        f"📞 {STORE_CONTACT}\n"
        f"📍 {STORE_LOCATION}\n"
        f"{STORE_CHANNEL}"
    )

    photos = [p for p in item.get("photos", []) if os.path.exists(p)]
    if len(photos) > 1:
        media = []
        opened = []
        for idx, p in enumerate(photos):
            f = open(p, "rb")
            opened.append(f)
            if idx == 0:
                media.append(types.InputMediaPhoto(f, caption=caption))
            else:
                media.append(types.InputMediaPhoto(f))
        bot.send_media_group(chat_id, media)
        for f in opened:
            f.close()
    elif len(photos) == 1:
        with open(photos[0], "rb") as f:
            bot.send_photo(chat_id, f, caption=caption)
    else:
        bot.send_message(chat_id, caption)

@bot.message_handler(commands=["start"])
def start(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("👖 ሱሪ (Pants)", "👔 ሸሚዝ (Shirts)")
    markup.row("🧥 ኳርተር ዚፕ", "👞 ጫማ (Shoes)")
    markup.row("📦 ትዕዛዝ ስጥ", "📍 አድራሻ / ስልክ")
    bot.send_message(
        message.chat.id,
        "ሰላም! የLabana Attire የናሙና AI ቦት ነው። የሚፈልጉትን ምድብ ይምረጡ፦",
        reply_markup=markup,
    )

@bot.message_handler(commands=["setprice"])
def set_price(message):
    if message.from_user.id != ADMIN_CHAT_ID:
        return
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        bot.reply_to(message, "አጠቃቀም: /setprice <key> <አዲስ_ዋጋ>")
        return
    key, new_price = parts[1], parts[2]
    products = load_products()
    if key not in products:
        bot.reply_to(message, f"'{key}' አልተገኘም።")
        return
    products[key]["price"] = new_price
    save_products(products)
    bot.reply_to(message, f"የ{key} ዋጋ ወደ '{new_price}' ተቀይሯል።")

@bot.message_handler(commands=["sold", "available"])
def set_status(message):
    if message.from_user.id != ADMIN_CHAT_ID:
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "አጠቃቀም: /sold <key> ወይም /available <key>")
        return
    key = parts[1].strip()
    products = load_products()
    if key not in products:
        bot.reply_to(message, f"'{key}' አልተገኘም።")
        return
    products[key]["status"] = "sold" if message.text.startswith("/sold") else "available"
    save_products(products)
    bot.reply_to(message, f"የ{key} ሁኔታ ወደ '{products[key]['status']}' ተቀይሯል።")

@bot.message_handler(func=lambda m: m.text == "👖 ሱሪ (Pants)")
def show_pants(message):
    send_product(message.chat.id, "olive_khaki_pants")

@bot.message_handler(func=lambda m: m.text == "👔 ሸሚዝ (Shirts)")
def show_shirts(message):
    send_product(message.chat.id, "pastel_pink_polo")

@bot.message_handler(func=lambda m: m.text == "🧥 ኳርተር ዚፕ")
def show_zip(message):
    send_product(message.chat.id, "quarter_zip")

@bot.message_handler(func=lambda m: m.text == "👞 ጫማ (Shoes)")
def show_shoes(message):
    send_product(message.chat.id, "mule_loafers")

@bot.message_handler(func=lambda m: m.text == "📍 አድራሻ / ስልክ")
def show_location(message):
    bot.send_message(
        message.chat.id,
        f"📍 {STORE_LOCATION}\n📞 {STORE_CONTACT}\n📣 {STORE_CHANNEL}",
    )

@bot.message_handler(func=lambda m: m.text == "📦 ትዕዛዝ ስጥ")
def start_order(message):
    user_orders[message.chat.id] = {"step": "item"}
    bot.send_message(message.chat.id, "የትኛውን ምርት ማዘዝ ይፈልጋሉ? (ለምሳሌ፡ Olive-Khaki Pants ወይም Pastel Pink Polo)")

@bot.message_handler(func=lambda m: m.chat.id in user_orders)
def order_flow(message):
    state = user_orders[message.chat.id]
    if state["step"] == "item":
        state["item"] = message.text
        state["step"] = "details"
        bot.send_message(message.chat.id, "ስም፣ ሳይዝ፣ ስልክ እና የዴሊቨሪ አድራሻዎን ይላኩ።")
    elif state["step"] == "details":
        msg = (
            "📥 አዲስ የናሙና ትዕዛዝ (Labana Attire)\n"
            f"ምርት: {state['item']}\n"
            f"ዝርዝር: {message.text}\n"
            f"ከ: @{message.from_user.username or message.from_user.id}"
        )
        if ADMIN_CHAT_ID:
            bot.send_message(ADMIN_CHAT_ID, msg)
        bot.send_message(message.chat.id, "ትዕዛዝዎ ተመዝግቧል! በቅርቡ እናረጋግጣለን።")
        del user_orders[message.chat.id]

@bot.message_handler(func=lambda m: True)
def ai_fallback(message):
    try:
        prompt = (
            f"አንተ የLabana Attire ({STORE_CHANNEL}) ረዳት ነህ። "
            f"አድራሻ: {STORE_LOCATION}፣ ስልክ: {STORE_CONTACT}። "
            f"በአጭሩ በአማርኛ መልስ። ጥያቄ: {message.text}"
        )
        res = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        bot.reply_to(message, res.text)
    except Exception:
        bot.reply_to(message, f"እባክዎ በ{STORE_CONTACT} ወይም በ{STORE_CHANNEL} ያረጋግጡ።")

load_products()
bot.infinity_polling()

def movies_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "📺 የፊልም ቻናል", "url": "https://t.me/YOUR_MOVIES_CHANNEL"}],
            [{"text": "⬅️ ወደ ዋና ምናሌ", "callback_data": "back_main"}],
        ]
    }


def forex_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "📊 የትምህርት ቻናል", "url": "https://t.me/YOUR_FOREX_CHANNEL"}],
            [{"text": "⬅️ ወደ ዋና ምናሌ", "callback_data": "back_main"}],
        ]
    }




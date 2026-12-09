import os
import requests

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
CHANNEL_LINK = "https://t.me/GkGajanandsir"


def send_test_message():
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    text = (
        "<b>भर्ती संबंधी जानकारी (टेस्ट):</b>\n"
        "बॉट कनेक्शन की जाँच सफल रही।\n\n"
        f"टेलीग्राम से जुड़ें: {CHANNEL_LINK}"
    )
    payload = {
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
    }
    resp = requests.post(url, data=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    print("Telegram response:", data)
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")


if __name__ == "__main__":
    send_test_message()

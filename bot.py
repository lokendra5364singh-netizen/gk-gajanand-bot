import os
import requests

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()
CHANNEL_LINK = "https://t.me/GkGajanandsir"


def send_test_pdf():
    pdf_content = (
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\n"
        b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n190\n%%EOF"
    )
    caption = (
        "<b>भर्ती संबंधी जानकारी (PDF टेस्ट):</b>\n"
        "RPSC / RSSB PDF डॉक्यूमेंट भेजने की जाँच सफल रही।\n\n"
        f"टेलीग्राम से जुड़ें: {CHANNEL_LINK}"
    )[:1024]

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument"
    resp = requests.post(
        url,
        data={
            "chat_id": CHAT_ID,
            "caption": caption,
            "parse_mode": "HTML",
        },
        files={"document": ("test_notification.pdf", pdf_content, "application/pdf")},
        timeout=30,
    )
    data = resp.json()
    print("Telegram sendDocument response:", data)
    resp.raise_for_status()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")


if __name__ == "__main__":
    send_test_pdf()

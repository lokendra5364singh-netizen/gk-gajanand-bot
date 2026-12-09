import json
import os
import requests

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
CHANNEL_LINK = "https://t.me/GkGajanandsir"
STATE_FILE = "seen_pdfs.json"

DIRECT_PDF_FEEDS = [
    {
        "board": "RPSC",
        "title": "RAS / RTS संयुक्त प्रतियोगी परीक्षा 2026 — आधिकारिक विज्ञप्ति (PDF)",
        "pdf_url": "https://www.resultbharat.com/NOTICE/RPSC-RAS-2026-Notification.pdf",
    },
    {
        "board": "RSSB",
        "title": "समान पात्रता परीक्षा (CET) स्नातक स्तर 2026 — विस्तृत विज्ञापन (PDF)",
        "pdf_url": "https://www.resultbharat.com/NOTICE/RSSB-CET-Graduate-Level-09-2026-Notification.pdf",
    },
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}


def load_seen_pdfs() -> set[str]:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return set(data)
    return set()


def save_seen_pdfs(seen: set[str]) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, ensure_ascii=False, indent=2)


def send_telegram_pdf(board: str, title: str, pdf_url: str, index: int) -> None:
    if not BOT_TOKEN or not CHAT_ID:
        raise RuntimeError("TELEGRAM_BOT_TOKEN या TELEGRAM_CHAT_ID सेट नहीं है।")

    pdf_resp = requests.get(pdf_url, headers=HEADERS, timeout=(10, 30))
    pdf_resp.raise_for_status()
    pdf_bytes = pdf_resp.content

    raw_name = pdf_url.split("/")[-1].split("?")[0] or f"notification_{index}.pdf"
    filename = raw_name if raw_name.lower().endswith(".pdf") else f"{raw_name}.pdf"

    clean_title = " ".join(title.split()) or f"{board} नई विज्ञप्ति / सूचना"
    caption = (
        f"<b>भर्ती संबंधी जानकारी ({board}):</b>\n"
        f"{clean_title}\n\n"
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
        files={"document": (filename, pdf_bytes, "application/pdf")},
        timeout=(10, 60),
    )
    data = resp.json()
    print(f"Sent {pdf_url} -> {data}")
    resp.raise_for_status()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")


def main() -> None:
    seen = load_seen_pdfs()
    updated = False

    for idx, item in enumerate(DIRECT_PDF_FEEDS, start=1):
        pdf_url = item["pdf_url"]
        if pdf_url not in seen:
            send_telegram_pdf(item["board"], item["title"], pdf_url, idx)
            seen.add(pdf_url)
            updated = True

    if updated:
        save_seen_pdfs(seen)


if __name__ == "__main__":
    main()

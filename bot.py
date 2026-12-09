import json
import os
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
CHANNEL_LINK = "https://t.me/GkGajanandsir"
STATE_FILE = "seen_pdfs.json"

PAGES_TO_SCAN = [
    {
        "board": "RAJASTHAN",
        "url": "https://rajasthangovtjob.com/",
    },
    {
        "board": "RPSC",
        "url": "https://new.pscnotes.com/index.php/rajasthan/rpsc-senior-teacher/answer-key",
    },
]


DIRECT_PDF_FEEDS = [
    {
        "board": "RPSC",
        "title": "RAS / RTS संयुक्त प्रतियोगी परीक्षा 2026 — आधिकारिक विज्ञप्ति (PDF)",
        "pdf_url": "https://www.resultbharat.com/NOTICE/RPSC-RAS-2026-Notification.pdf",
    }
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


def send_telegram_pdf(board: str, title: str, pdf_url: str) -> None:
    if not BOT_TOKEN or not CHAT_ID:
        raise RuntimeError("TELEGRAM_BOT_TOKEN या TELEGRAM_CHAT_ID सेट नहीं है।")

    pdf_resp = requests.get(pdf_url, headers=HEADERS, timeout=(10, 30))
    pdf_resp.raise_for_status()
    pdf_bytes = pdf_resp.content

    raw_name = pdf_url.split("/")[-1].split("?")[0] or "notification.pdf"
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


def fetch_pdf_links(page_url: str) -> list[tuple[str, str]]:
    resp = requests.get(page_url, headers=HEADERS, timeout=(10, 20))
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    found: list[tuple[str, str]] = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        full_url = urljoin(page_url, href)
        if ".pdf" in full_url.lower():
            link_text = a.get_text(" ", strip=True)
            parent_text = a.parent.get_text(" ", strip=True) if a.parent else ""
            title = link_text or parent_text
            found.append((full_url, title))
    return found


def main() -> None:
    seen = load_seen_pdfs()
    updated = False

    for item in DIRECT_PDF_FEEDS:
        pdf_url = item["pdf_url"]
        if pdf_url not in seen:
            try:
                send_telegram_pdf(item["board"], item["title"], pdf_url)
                seen.add(pdf_url)
                updated = True
            except Exception as exc:
                print(f"Error sending feed PDF ({pdf_url}): {exc}")

    for entry in PAGES_TO_SCAN:
        board = entry["board"]
        page_url = entry["url"]
        try:
            pdfs = fetch_pdf_links(page_url)
            for pdf_url, title in pdfs:
                if pdf_url not in seen:
                    send_telegram_pdf(board, title, pdf_url)
                    seen.add(pdf_url)
                    updated = True
        except Exception as exc:
            print(f"Error checking {board} ({page_url}): {exc}")

    if updated:
        save_seen_pdfs(seen)


if __name__ == "__main__":
    main()

import html
import json
import os
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
CHANNEL_LINK = "https://t.me/GkGajanandsir"
SEEN_FILE = "seen_pdfs.json"

PAGES = [
    ("RSSB", "https://rssb.rajasthan.gov.in/"),
    ("RPSC", "https://rpsc.rajasthan.gov.in/"),
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"
}


def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_seen(seen):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, ensure_ascii=False, indent=2)


def clean_text(text):
    return re.sub(r"\s+", " ", (text or "")).strip()


def translate_to_hindi_if_needed(text):
    clean = clean_text(text)
    if not clean:
        return "नई भर्ती संबंधी सूचना / पीडीएफ"
    if re.search(r"[\u0900-\u097F]", clean):
        return clean
    try:
        resp = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": "auto", "tl": "hi", "dt": "t", "q": clean},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        translated = "".join(part[0] for part in data[0] if part and part[0]).strip()
        return translated or clean
    except Exception:
        return clean


def build_caption(source_name, raw_title):
    hindi_info = translate_to_hindi_if_needed(raw_title)
    footer = f"\n\nटेलीग्राम से जुड़ें: {CHANNEL_LINK}"

    safe_info = html.escape(hindi_info)
    safe_footer = html.escape(footer)
    header = f"<b>भर्ती संबंधी जानकारी ({html.escape(source_name)}):</b>\n"

    max_len = 1024
    reserved = len(header) + len(safe_footer)
    if reserved >= max_len:
        return f"<b>भर्ती अपडेट:</b>\n{safe_footer}"[:max_len]

    allowed_info_len = max_len - reserved
    if len(safe_info) > allowed_info_len:
        safe_info = safe_info[: max(0, allowed_info_len - 1)] + "…"

    return f"{header}{safe_info}{safe_footer}"


def find_pdfs(source_name, page_url):
    found = []
    resp = requests.get(page_url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        full_url = urljoin(page_url, href)
        if ".pdf" in full_url.lower():
            title = clean_text(a.get_text()) or full_url.split("/")[-1]
            found.append((source_name, title, full_url))
    return found


def send_pdf_to_channel(source_name, title, pdf_url):
    pdf_resp = requests.get(pdf_url, headers=HEADERS, timeout=60)
    pdf_resp.raise_for_status()

    filename = pdf_url.split("/")[-1].split("?")[0] or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        filename += ".pdf"

    caption = build_caption(source_name, title)
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument"

    files = {"document": (filename, pdf_resp.content, "application/pdf")}
    data = {
        "chat_id": CHAT_ID,
        "caption": caption,
        "parse_mode": "HTML",
    }

    tg_resp = requests.post(url, data=data, files=files, timeout=120)
    tg_resp.raise_for_status()
    result = tg_resp.json()
    if not result.get("ok"):
        raise RuntimeError(f"Telegram API error: {result}")


def main():
    seen = load_seen()
    updated = False

    for source_name, page_url in PAGES:
        try:
            pdfs = find_pdfs(source_name, page_url)
            for src, title, pdf_url in pdfs:
                if pdf_url in seen:
                    continue
                send_pdf_to_channel(src, title, pdf_url)
                seen.add(pdf_url)
                updated = True
        except Exception as e:
            print(f"Error checking {source_name} ({page_url}): {e}")

    if updated:
        save_seen(seen)


if __name__ == "__main__":
    main()

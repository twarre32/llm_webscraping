import os
import requests
from bs4 import BeautifulSoup
from .config import Settings

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "Referer": "https://www.depop.com/",
}

def _write_blob(blob: str, out_path: str | None = None) -> str:
    os.makedirs(Settings.DATA_DIR, exist_ok=True)
    out_file = out_path or os.path.join(Settings.DATA_DIR, "raw_blob.txt")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(blob)
    return blob

def _extract_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    # Shop name (often in h1) + full page visible text
    parts = []
    h1 = soup.find("h1")
    if h1:
        parts.append(h1.get_text(" ", strip=True))
    parts.append(soup.get_text("\n", strip=True))
    return "\n\n".join(parts)

def collect_blob(url: str = None, out_path: str = None) -> str:
    """
    Strategy:
      1) requests with realistic headers
      2) cloudscraper (handles many Cloudflare pages)
      3) manual fallback: if data/manual_blob.txt exists, use it
    """
    url = url or Settings.SOURCE_URL
    os.makedirs(Settings.DATA_DIR, exist_ok=True)

    # 1) Try plain requests
    try:
        r = requests.get(url, headers=DEFAULT_HEADERS, timeout=30)
        if r.status_code == 200 and "<html" in r.text.lower():
            return _write_blob(_extract_text(r.text), out_path)
        else:
            r.raise_for_status()
    except Exception as e:
        last_err = e

    # 2) Try cloudscraper
    try:
        import cloudscraper  # type: ignore
        scraper = cloudscraper.create_scraper(browser={"browser": "chrome", "platform": "windows", "mobile": False})
        r2 = scraper.get(url, headers=DEFAULT_HEADERS, timeout=45)
        if r2.status_code == 200 and "<html" in r2.text.lower():
            return _write_blob(_extract_text(r2.text), out_path)
        else:
            r2.raise_for_status()
    except Exception as e:
        last_err = e  # keep for error message

    # 3) Manual fallback
    manual_path = os.path.join(Settings.DATA_DIR, "manual_blob.txt")
    if os.path.exists(manual_path):
        with open(manual_path, "r", encoding="utf-8") as f:
            blob = f.read().strip()
        if blob:
            return _write_blob(blob, out_path)

    # If we got here, all attempts failed
    raise RuntimeError(
        "Failed to collect page (403 or blocked). "
        "Try creating data/manual_blob.txt with pasted page text and re-run. "
        f"Last error: {repr(last_err)}"
    )

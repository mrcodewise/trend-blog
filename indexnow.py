"""
Tell search engines (Bing, Yandex, Seznam, Naver, Yep) about pages that changed, using IndexNow.
Google doesn't take part in IndexNow; it finds your pages through the sitemap in Search Console.
The GitHub robot runs this after each publish. You can also run it yourself:  python indexnow.py
"""
from pathlib import Path

import requests

import config

ROOT = Path(__file__).parent


def main():
    if not config.INDEXNOW_KEY:
        print("ℹ️  IndexNow skipped (no INDEXNOW_KEY in config.py)")
        return
    f = ROOT / "indexnow_urls.txt"
    urls = [u for u in f.read_text(encoding="utf-8").split() if u] if f.exists() else []
    if not urls:
        print("ℹ️  IndexNow: nothing new to submit")
        return
    host = config.SITE_URL.split("://", 1)[-1].strip("/")
    body = {"host": host, "key": config.INDEXNOW_KEY,
            "keyLocation": f"{config.SITE_URL.rstrip('/')}/{config.INDEXNOW_KEY}.txt", "urlList": urls[:10000]}
    try:
        r = requests.post("https://api.indexnow.org/indexnow", json=body, timeout=30)
        print(f"📣 IndexNow: sent {len(urls)} URL(s), answer {r.status_code}")
    except Exception as e:  # never fail the robot over this
        print(f"⚠️  IndexNow failed: {e}")


if __name__ == "__main__":
    main()

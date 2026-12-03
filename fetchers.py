"""
Functions that collect trends.

- Google: free public RSS feed from Google Trends (no key needed).
- YouTube: official YouTube Data API "most popular" chart (free key needed).
- X and Instagram: no free official source, so you add them by hand in manual.json.
"""
import re
import urllib.parse
import xml.etree.ElementTree as ET

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (TrendBlog/1.0)"}


def _local(tag):
    """'{namespace}approx_traffic' -> 'approx_traffic'"""
    return tag.rsplit("}", 1)[-1]


def _traffic_number(label):
    """'200K+' -> 200000, '1M+' -> 1000000 (used only for sorting / bar widths)."""
    m = re.match(r"([\d.,]+)\s*([KkMm]?)", label or "")
    if not m:
        return 0
    num = float(m.group(1).replace(",", ""))
    mult = {"k": 1_000, "m": 1_000_000}.get(m.group(2).lower(), 1)
    return int(num * mult)


def parse_google_rss(xml_text, country="US", top_n=5):
    """Turn the Google Trends RSS text into a list of simple dictionaries."""
    root = ET.fromstring(xml_text)
    trends = []
    for item in root.iter("item"):
        t = {"title": "", "traffic": "", "started": "", "picture": "", "news": []}
        for child in item:
            name = _local(child.tag)
            if name == "title":
                t["title"] = (child.text or "").strip()
            elif name == "approx_traffic":
                t["traffic"] = (child.text or "").strip()
            elif name == "pubDate":
                t["started"] = (child.text or "").strip()
            elif name == "picture":
                t["picture"] = (child.text or "").strip()
            elif name == "news_item":
                news = {_local(c.tag).replace("news_item_", ""): (c.text or "").strip() for c in child}
                if news.get("title"):
                    t["news"].append(news)
        if t["title"]:
            t["traffic_num"] = _traffic_number(t["traffic"])
            q = urllib.parse.quote_plus(t["title"])
            t["explore_url"] = f"https://trends.google.com/trends/explore?q={q}&geo={country}"
            trends.append(t)
    # Biggest searches first
    trends.sort(key=lambda x: x["traffic_num"], reverse=True)
    return trends if top_n is None else trends[:top_n]


def fetch_google(country="US", top_n=None):
    url = f"https://trends.google.com/trending/rss?geo={country}"
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return parse_google_rss(r.content, country, top_n)


def parse_youtube_json(data):
    videos = []
    for v in data.get("items", []):
        sn, st = v.get("snippet", {}), v.get("statistics", {})
        thumbs = sn.get("thumbnails", {})
        thumb = (thumbs.get("medium") or thumbs.get("default") or {}).get("url", "")
        videos.append({
            "title": sn.get("title", ""),
            "channel": sn.get("channelTitle", ""),
            "views": int(st.get("viewCount", 0) or 0),
            "likes": int(st.get("likeCount", 0) or 0),
            "published": sn.get("publishedAt", "")[:10],
            "thumbnail": thumb,
            "url": f"https://www.youtube.com/watch?v={v.get('id', '')}",
        })
    return videos


def fetch_youtube(api_key, country="US", top_n=5):
    if not api_key:
        return []
    r = requests.get(
        "https://www.googleapis.com/youtube/v3/videos",
        params={"part": "snippet,statistics", "chart": "mostPopular",
                "regionCode": country, "maxResults": top_n, "key": api_key},
        timeout=20,
    )
    r.raise_for_status()
    return parse_youtube_json(r.json())


def merge_google(pool, fresh):
    """Add the latest fetch to today's pool of trends.

    Google's RSS feed only lists the ~10 NEWEST trends, so one fetch misses big stories that
    started hours ago. Fetching every 2 hours and keeping everything seen today (with the
    highest search volume seen) gives a much truer "biggest trends of the day" list.
    """
    by_key = {t["title"].lower(): t for t in pool}
    for t in fresh:
        key = t["title"].lower()
        old = by_key.get(key)
        if not old:
            by_key[key] = t
            continue
        if t.get("traffic_num", 0) >= old.get("traffic_num", 0):
            old["traffic"], old["traffic_num"] = t["traffic"], t["traffic_num"]
        seen = {n.get("url") for n in old.get("news", [])}
        old["news"] = old.get("news", []) + [n for n in t.get("news", []) if n.get("url") not in seen]
        if not old.get("picture"):
            old["picture"] = t.get("picture", "")
    return sorted(by_key.values(), key=lambda x: x.get("traffic_num", 0), reverse=True)

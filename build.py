"""
BUILD YOUR TREND BLOG

    python build.py              -> fetch today's trends + build the website
    python build.py --serve      -> same, then open it in your browser
    python build.py --no-fetch   -> rebuild only (after editing manual.json)
    python build.py --sample     -> use built-in sample data (works offline)
    python build.py --ai-only --date 2026-12-01  -> re-write the AI text for a saved day (no fetching)

Every run adds the newest Google trends to today's pool, so running every 2 hours
(the GitHub robot does this for you) catches the day's biggest stories.

The finished website is written to the  site/  folder.
Each day is saved in  data/posts/YYYY-MM-DD.json  so your blog keeps an archive.
"""
import argparse
import datetime as dt
import http.server
import json
import re
import unicodedata
import shutil
import socketserver
import sys
import threading
import webbrowser
from email.utils import format_datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

import ai_writer
import config
import fetchers

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "posts"
SITE = ROOT / "site"
SAMPLE = ROOT / "sample"


def load_manual():
    path = ROOT / "manual.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"\n❌ manual.json has a typo (line {e.lineno}, column {e.colno}): {e.msg}\n"
                 "   Tip: every item needs a comma between them, and text needs \"double quotes\".")


TOPIC_ORDER = ["Business", "Tech", "Politics", "Sports", "Entertainment", "Weather", "Science", "Other"]
TOPIC_BLURBS = {
    "Business": "Markets, companies and money stories people are searching for, and what they mean for your wallet.",
    "Tech": "Gadgets, apps and AI: the tech searches taking off today, explained simply.",
    "Politics": "The political names and decisions people are looking up, explained without the spin.",
    "Sports": "Big games, breakout players and trades: why these sports searches are spiking.",
    "Entertainment": "Movies, music, TV and celebrities everyone's searching for right now.",
    "Weather": "Storms, alerts and forecasts driving searches, and what they mean for your plans.",
    "Science": "Discoveries, space and health news people want explained.",
    "Other": "Everything else people can't stop searching for.",
}


def slugify(text):
    s = re.sub(r"[^\w\s-]", "", unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()).strip().lower()
    return re.sub(r"[\s_-]+", "-", s)[:70].strip("-") or "trend"


def readable(title):
    """True if the title uses the Latin alphabet (so Korean, Arabic, etc. can be hidden)."""
    return all(not ch.isalpha() or ord(ch) < 0x250 for ch in title)


def shown_trends(pool, notes=None):
    """The trends that appear on the site: readable, not flagged as unsafe for ads, biggest first."""
    notes = notes or {}
    trends = [t for t in pool if readable(t["title"])] if config.LATIN_ONLY else list(pool)
    trends = [t for t in trends if not notes.get(ai_writer.key(t["title"]), {}).get("skip")]
    return trends[: config.TOP_N]


def today_str():
    """Today's date in your TIMEZONE (so a 9pm New York run counts as today, not tomorrow)."""
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo(config.TIMEZONE)).date().isoformat()
    except Exception:  # no time-zone data on this computer: fall back to its own clock
        return dt.date.today().isoformat()


def now_local():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo(config.TIMEZONE))
    except Exception:
        return dt.datetime.now()


def collect(date_str, use_sample):
    """Gather today's trends and save them as one blog post."""
    post_file = DATA / f"{date_str}.json"
    post = json.loads(post_file.read_text(encoding="utf-8")) if post_file.exists() else {}
    if use_sample:
        post["sample"] = True
    elif post.get("sample"):
        post = {}  # throw away test data when real data arrives
    post["date"] = date_str
    t = now_local()
    post["updated_at"] = f"{(t.hour % 12) or 12}:{t.minute:02d} {'AM' if t.hour < 12 else 'PM'} ET"

    # --- Google: add the newest trends to today's pool, show the biggest ---
    try:
        if use_sample:
            xml = (SAMPLE / "google_sample.xml").read_text(encoding="utf-8")
            fresh = fetchers.parse_google_rss(xml, config.COUNTRY, None)
        else:
            fresh = fetchers.fetch_google(config.COUNTRY)
        post["google_pool"] = fetchers.merge_google(post.get("google_pool") or post.get("google") or [], fresh)
        post["google"] = shown_trends(post["google_pool"], post.get("notes"))
        print(f"✅ Google: {len(fresh)} new, {len(post['google_pool'])} seen today, showing top {len(post['google'])}")
    except Exception as e:  # keep going even if one source fails
        print(f"⚠️  Google fetch failed ({e}). Keeping any earlier data.")
        post.setdefault("google", [])

    # --- YouTube ---
    try:
        if use_sample:
            data = json.loads((SAMPLE / "youtube_sample.json").read_text(encoding="utf-8"))
            post["youtube"] = fetchers.parse_youtube_json(data)[: config.TOP_N]
        elif config.YOUTUBE_API_KEY:
            post["youtube"] = fetchers.fetch_youtube(config.YOUTUBE_API_KEY, config.COUNTRY, config.TOP_N)
        else:
            print("ℹ️  YouTube skipped (no YOUTUBE_API_KEY). See README step 6.")
            post.setdefault("youtube", [])
        if post.get("youtube"):
            print(f"✅ YouTube: {len(post['youtube'])} videos")
    except Exception as e:
        print(f"⚠️  YouTube fetch failed ({e}). Check your API key.")
        post.setdefault("youtube", [])

    save_manual_into(post)
    if not use_sample:
        run_ai(post)
        if post.get("google_pool"):  # drop anything the AI flagged as unsafe for ads
            post["google"] = shown_trends(post["google_pool"], post.get("notes"))
    DATA.mkdir(parents=True, exist_ok=True)
    post_file.write_text(json.dumps(post, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"💾 Saved {post_file.relative_to(ROOT)}")


def run_ai(post):
    if not config.AI_ENABLED:
        return
    if not config.ANTHROPIC_API_KEY:
        print("ℹ️  AI writer skipped (no ANTHROPIC_API_KEY). See README step 6b.")
        return
    try:
        ai_writer.enrich(post, config, need_headline=not post.get("headline_manual"))
        ai_writer.label(post, config)
    except Exception as e:  # never let the AI step stop the site from updating
        print(f"⚠️  AI writer failed ({e}). The page is built without explanations.")


def save_manual_into(post):
    """Use manual.json only on the day it is dated for, so old headlines never repeat."""
    manual = load_manual()
    if manual.get("date") != post["date"]:
        if any(manual.get(k) for k in ("headline", "intro", "x", "instagram", "picks")):
            print(f"ℹ️  manual.json is dated {manual.get('date') or '(no date)'}, not {post['date']}, so it isn't used today.")
        return
    for key in ("headline", "intro", "x", "instagram", "picks"):
        if manual.get(key):
            post[key] = manual[key]
    if manual.get("takes"):
        post["takes"] = {ai_writer.key(k): v for k, v in manual["takes"].items() if v}
    post["headline_manual"] = bool(manual.get("headline"))


def fmt_num(n):
    n = int(n or 0)
    for size, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if n >= size:
            return f"{n / size:.1f}".rstrip("0").rstrip(".") + suffix
    return str(n)


def nice_date(date_str):
    d = dt.date.fromisoformat(date_str)
    return d.strftime("%A, %B ") + str(d.day) + d.strftime(", %Y")


def build_site():
    posts = []
    manual = load_manual()
    for f in sorted(DATA.glob("*.json"), reverse=True):
        p = json.loads(f.read_text(encoding="utf-8"))
        p.setdefault("date", f.stem)
        if p.get("google_pool"):
            p["google"] = shown_trends(p["google_pool"], p.get("notes"))
        notes = p.get("notes", {})
        takes = dict(p.get("takes") or {})
        if manual.get("date") == p["date"]:  # your latest "Our take" lines, even before the next fetch
            takes.update({ai_writer.key(k): v for k, v in (manual.get("takes") or {}).items() if v})
        for g in p.get("google", []):
            g.update(notes.get(ai_writer.key(g["title"]), {}))
            g["page"] = f"trends/{p['date']}-{slugify(g['title'])}.html"
            g["cat_slug"] = slugify(g.get("category") or "other")
            g["take"] = takes.get(ai_writer.key(g["title"]), "")
            g["name"] = g.get("display") or (g["title"][:1].upper() + g["title"][1:])
        if not p.get("headline"):
            g = p.get("google") or []
            p["headline"] = p.get("ai_headline") or (
                f"Trending today: {g[0]['title'].capitalize()}" if g else "Today's trends")
        p["intro"] = p.get("intro") or p.get("ai_intro", "")
        p["picks"] = p.get("picks") or p.get("ai_picks", [])
        posts.append(p)
    if not posts:
        sys.exit("No posts yet. Run:  python build.py --sample")
    real = [p for p in posts if not p.get("sample")]
    posts = real or posts  # sample days are only shown when there's no real data yet

    env = Environment(loader=FileSystemLoader(ROOT / "templates"),
                      autoescape=select_autoescape(["html", "xml"]))
    env.filters["num"] = fmt_num
    env.filters["nicedate"] = nice_date
    env.filters["cap"] = lambda s: (s[:1].upper() + s[1:]) if s else s
    env.filters["slug"] = slugify
    env.filters["shortdate"] = lambda d: dt.date.fromisoformat(d).strftime("%b ") + str(dt.date.fromisoformat(d).day)
    env.filters["zip_faq"] = lambda _qs, faq: [
        {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faq]
    env.filters["paras"] = lambda text: [x.strip() for x in re.split(r"\n\s*\n", text or "") if x.strip()]

    # Topic hubs: one card per trend (latest day it trended), newest first
    topics = {}
    for p in posts:
        for g in p.get("google", []):
            if not g.get("category"):
                continue
            group = topics.setdefault(g["category"], {})
            k = ai_writer.key(g["title"])
            if k in group:
                group[k]["days"].append(p["date"])
                group[k]["best"] = max(group[k]["best"], g.get("traffic_num", 0))
            else:
                group[k] = {"trend": g, "date": p["date"], "days": [p["date"]], "best": g.get("traffic_num", 0)}
    topic_list = [{"name": c, "slug": slugify(c), "count": len(topics[c]), "blurb": TOPIC_BLURBS.get(c, "")}
                  for c in TOPIC_ORDER + sorted(set(topics) - set(TOPIC_ORDER)) if c in topics]
    common = {"cfg": config, "year": dt.date.today().year, "updated": posts[0]["date"], "topics": topic_list,
              "updated_at": posts[0].get("updated_at", ""),
              "build_id": dt.datetime.now().strftime("%Y%m%d%H%M")}

    if SITE.exists():
        shutil.rmtree(SITE)
    for sub in ("posts", "trends", "topics"):
        (SITE / sub).mkdir(parents=True)
    shutil.copytree(ROOT / "static", SITE / "static")

    for p in posts:
        html = env.get_template("post.html").render(post=p, prefix="../", active="today", **common)
        (SITE / "posts" / f"{p['date']}.html").write_text(html, encoding="utf-8")

    # One page per trend: the full story, FAQ, news links and related trends
    trend_pages = []
    seen_before = {}
    for p in reversed(posts):  # oldest first, so we know where a trend appeared earlier
        for g in p.get("google", []):
            k = ai_writer.key(g["title"])
            earlier = list(seen_before.get(k, []))
            g["earlier"] = earlier
            seen_before.setdefault(k, []).append({"date": p["date"], "page": g["page"]})
    for p in posts:
        for g in p.get("google", []):
            others = [x for x in p["google"] if x is not g]
            html = env.get_template("trend.html").render(trend=g, post=p, others=others, prefix="../",
                                                         active=g["cat_slug"], **common)
            (SITE / g["page"]).write_text(html, encoding="utf-8")
            if g.get("article"):  # only full stories go in the sitemap; thin pages stay out of Google
                trend_pages.append(g["page"])

    for t in topic_list:
        items = sorted(topics[t["name"]].values(), key=lambda i: (i["date"], i["best"]), reverse=True)[:60]
        recent = [i for i in items if i["date"] >= items[0]["date"][:8] + "01"] or items  # this month
        featured = sorted(recent, key=lambda i: i["best"], reverse=True)[:3]
        rest = [i for i in items if i not in featured]
        subs = {}
        for i in items:
            if i["trend"].get("subtopic"):
                subs[i["trend"]["subtopic"]] = subs.get(i["trend"]["subtopic"], 0) + 1
        html = env.get_template("topic.html").render(
            topic=t, featured=featured, items=rest, all_items=items, subtopics=sorted(subs.items(), key=lambda x: -x[1]),
            top_item=featured[0] if featured else None, prefix="../", active=t["slug"], **common)
        (SITE / "topics" / f"{t['slug']}.html").write_text(html, encoding="utf-8")

    html = env.get_template("index.html").render(post=posts[0], posts=posts, prefix="", active="today", **common)
    (SITE / "index.html").write_text(html, encoding="utf-8")

    # About / Contact / Privacy: AdSense and readers expect these
    for name in ("about", "contact", "privacy"):
        html = env.get_template(f"{name}.html").render(prefix="", active=name, **common)
        (SITE / f"{name}.html").write_text(html, encoding="utf-8")

    # RSS feed + sitemap (help Google and readers find new posts)
    base = config.SITE_URL.rstrip("/")
    items = "".join(
        f"<item><title>{xml_escape(p['headline'])}</title>"
        f"<link>{base}/posts/{p['date']}.html</link>"
        f"<pubDate>{format_datetime(dt.datetime.fromisoformat(p['date']).replace(tzinfo=dt.timezone.utc))}</pubDate></item>"
        for p in posts[:30])
    (SITE / "feed.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>{xml_escape(config.SITE_NAME)}</title><link>{base}/</link>"
        f"<description>{xml_escape(config.SITE_TAGLINE)}</description>{items}</channel></rss>",
        encoding="utf-8")
    stamp = now_local().isoformat(timespec="minutes")
    entries = [(f"{base}/", stamp)]
    entries += [(f"{base}/posts/{p['date']}.html", p["date"]) for p in posts]
    entries += [(f"{base}/{u}", u.split("/")[1][:10]) for u in trend_pages]
    entries += [(f"{base}/topics/{t['slug']}.html", stamp) for t in topic_list]
    entries += [(f"{base}/{n}.html", posts[-1]["date"]) for n in ("about", "contact", "privacy")]
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc><lastmod>{m}</lastmod></url>" for u, m in entries) + "</urlset>", encoding="utf-8")
    # Pages that changed today: sent to Bing & co. via IndexNow after the site is published
    today = posts[0]["date"]
    fresh = [u for u, m in entries if m.startswith(today) or m == stamp]
    (ROOT / "indexnow_urls.txt").write_text("\n".join(fresh), encoding="utf-8")
    if config.INDEXNOW_KEY:
        (SITE / f"{config.INDEXNOW_KEY}.txt").write_text(config.INDEXNOW_KEY, encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    domain = base.split("://", 1)[-1]
    if not domain.endswith((".github.io", ".netlify.app")):
        (SITE / "CNAME").write_text(domain + "\n", encoding="utf-8")  # tells GitHub Pages your domain
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    if config.ADSENSE_CLIENT:
        pub = config.ADSENSE_CLIENT.replace("ca-", "")
        (SITE / "ads.txt").write_text(f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    print(f"🌐 Built {len(posts)} day(s), {sum(len(p.get('google', [])) for p in posts)} trend page(s) ({len(trend_pages)} full stories), {len(topic_list)} topic(s) into site/")


def xml_escape(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def serve(port=8000):
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(SITE), **k)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        url = f"http://localhost:{port}/"
        print(f"\n👀 Preview running at {url}   (press Ctrl+C to stop)")
        threading.Timer(1, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


def main():
    ap = argparse.ArgumentParser(description="Build the trend blog")
    ap.add_argument("--sample", action="store_true", help="use offline sample data")
    ap.add_argument("--no-fetch", action="store_true", help="only rebuild the site")
    ap.add_argument("--serve", action="store_true", help="open a local preview")
    ap.add_argument("--date", default=None, help="post date YYYY-MM-DD (default: today)")
    ap.add_argument("--ai-only", action="store_true", help="re-write the AI text for a saved day, no fetching")
    args = ap.parse_args()
    args.date = args.date or today_str()

    if args.ai_only:
        f = DATA / f"{args.date}.json"
        if not f.exists():
            sys.exit(f"No saved day {args.date}")
        post = json.loads(f.read_text(encoding="utf-8"))
        post.pop("notes", None)
        post.pop("ai_headline_for", None)
        save_manual_into(post)
        run_ai(post)
        f.write_text(json.dumps(post, indent=2, ensure_ascii=False), encoding="utf-8")
    elif not args.no_fetch:
        collect(args.date, args.sample)
    build_site()
    if args.serve:
        serve()


if __name__ == "__main__":
    main()

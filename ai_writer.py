"""
AI WRITER: Claude explains why each Google trend is trending, and writes the day's
headline, intro and two content ideas. This original writing is what makes your pages
worth reading (and what Google AdSense looks for), instead of a bare list of links.

Only trends that haven't been explained yet are sent, so re-running costs very little.
"""
import json
import re

import requests

API_URL = "https://api.anthropic.com/v1/messages"


def key(title):
    """'El Niño.' and 'el nino' match the same trend."""
    return re.sub(r"[^\w ]", "", (title or "").lower()).strip()

RULES = """You write for whytrendingtoday.com, a site that explains what people are searching for and why.
House rules:
- Original, plain-English writing. Never copy or closely paraphrase a news article.
- Confirm facts with web search. If the reason for a trend is unclear, say search interest jumped
  after news reports and details are still emerging. Never guess.
- Neutral on politics. Calm and respectful about deaths, injuries and disasters; no speculation.
- Explain, never advise: no "buy", "sell" or "invest in".
- No invented quotes, people or numbers."""


def _ask(cfg, prompt, max_tokens=4000):
    headers = {"x-api-key": cfg.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01",
               "content-type": "application/json"}
    body = {"model": cfg.CLAUDE_MODEL, "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
            "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 8}]}
    r = requests.post(API_URL, headers=headers, json=body, timeout=300)
    if r.status_code == 400 and "tool" in r.text.lower():  # web search not available on this account
        body.pop("tools")
        r = requests.post(API_URL, headers=headers, json=body, timeout=300)
    if r.status_code != 200:
        raise RuntimeError(f"Claude API error {r.status_code}: {r.text[:300]}")
    text = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
    m = re.search(r"<json>(.*?)</json>", text, re.S)
    if not m:
        raise RuntimeError("Claude's answer had no <json> block")
    return json.loads(m.group(1))


def enrich(post, cfg, need_headline):
    """Adds post['notes'] (one explainer per trend) and, if needed, headline/intro/picks."""
    notes = post.setdefault("notes", {})
    shown = post.get("google", [])
    todo = [g for g in shown if key(g["title"]) not in notes]
    top = shown[0]["title"] if shown else ""
    headline_stale = need_headline and post.get("ai_headline_for") != top
    if not todo and not headline_stale:
        print("🤖 AI: nothing new to write")
        return

    def line(g):
        news = "; ".join(f"{n.get('title')} ({n.get('source')}) {n.get('url')}" for n in g.get("news", [])[:3])
        return f"- {g['title']} | {g.get('traffic')} searches | news: {news or 'none'}"

    ask_headline = (
        'Also write "headline" (under 90 characters, newspaper style, about the biggest story) and '
        '"intro" (2 sentences: what leads today and what else people are searching for), and "picks": '
        'two video ideas for creators, [{"title": "Short: ...", "summary": "one line"}, '
        '{"title": "Long-form: ...", "summary": "one line"}].' if headline_stale else
        'Set "headline", "intro" and "picks" to null.')
    all_today = "\n".join(line(g) for g in shown)
    prompt = f"""{RULES}

Today's top Google searches in the {cfg.COUNTRY}, biggest first:
{all_today}

Write an explainer for EACH of these trends: {" | ".join(g["title"] for g in todo) or "(none)"}
For each: "why" = 2-3 sentences on what happened and why people are searching;
"money_angle" = one sentence on why it matters for people's money, work or tech use, or "" if it doesn't;
"category" = one of Business, Tech, Entertainment, Sports, Politics, Weather, Science, Other.
{ask_headline}

Return ONLY JSON inside <json></json>:
{{"trends": [{{"title": "exact title from the list", "why": "...", "money_angle": "...", "category": "..."}}],
 "headline": "...", "intro": "...", "picks": [...]}}"""

    print(f"🤖 AI: explaining {len(todo)} trend(s){' + writing the headline' if headline_stale else ''}...")
    out = _ask(cfg, prompt)
    for t in out.get("trends", []):
        if t.get("title") and t.get("why"):
            notes[key(t["title"])] = {k: (t.get(k) or "") for k in ("why", "money_angle", "category")}
    if headline_stale and out.get("headline"):
        post["ai_headline"], post["ai_intro"] = out["headline"], out.get("intro") or ""
        post["ai_picks"] = [p for p in (out.get("picks") or []) if p.get("title")]
        post["ai_headline_for"] = top
    print("✅ AI: done")

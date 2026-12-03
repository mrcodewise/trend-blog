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
- No invented quotes, people or numbers.
- Write as a finished article for readers. Never mention yourself, your research, searches or
  "sources I checked" (no "I", "we couldn't confirm"). If a detail isn't confirmed, simply leave it out.
- Double-check which team, company or country each person belongs to right now."""


def _ask(cfg, prompt, max_tokens=4000, search=True):
    headers = {"x-api-key": cfg.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01",
               "content-type": "application/json"}
    body = {"model": cfg.CLAUDE_MODEL, "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
            "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 8}]}
    if not search:
        body.pop("tools")
    r = requests.post(API_URL, headers=headers, json=body, timeout=600)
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
    todo = [g for g in shown if "article" not in notes.get(key(g["title"]), {})]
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
For each trend:
- "why" = 2-3 sentences on what happened and why people are searching (shown on the front page);
- "money_angle" = one sentence on why it matters for people's money, work or tech use, or "" if it doesn't;
- "category" = one of Business, Tech, Entertainment, Sports, Politics, Weather, Science, Other;
- "skip" = true if the trend is mainly about sexual/adult content, graphic violence or gore, self-harm,
  hate, a private (non-famous) person, or anything else Google AdSense does not allow ads next to;
  otherwise false. (News about a public figure's death is fine when written calmly and respectfully.)
- "display" = the trend written properly for a headline, with correct capitals and punctuation
  (e.g. "Ayo Dosunmu", "Washington vs. USC", "Texas A&M basketball", "Winter weather advisory");
- "subtopic" = a 1-3 word label readers recognise, e.g. "NBA", "College basketball", "Colombian soccer",
  "Arizona weather", "Stock market", "AI", "Movies";
- "article" = the full story for the trend's own page, 250-450 words, as 3-4 sections. Use these headings
  where they fit: "What happened", "The background", "Why it matters", "What to watch next".
  [{{"heading": "...", "text": "plain text; separate paragraphs with a blank line"}}]. No markdown, no links;
- "faq" = 2-3 short questions people are likely typing into Google about it, with 1-2 sentence answers:
  [{{"q": "...", "a": "..."}}].
{ask_headline}

Return ONLY JSON inside <json></json>:
{{"trends": [{{"title": "exact title from the list", "why": "...", "money_angle": "...", "category": "...",
              "article": [...], "faq": [...]}}],
 "headline": "...", "intro": "...", "picks": [...]}}"""

    print(f"🤖 AI: explaining {len(todo)} trend(s){' + writing the headline' if headline_stale else ''}...")
    out = _ask(cfg, prompt, max_tokens=16000)
    for t in out.get("trends", []):
        if t.get("title") and t.get("why"):
            note = {k: (t.get(k) or "") for k in ("why", "money_angle", "category", "subtopic", "display")}
            note["article"] = [a for a in (t.get("article") or []) if a.get("text")]
            note["faq"] = [f for f in (t.get("faq") or []) if f.get("q") and f.get("a")]
            note["skip"] = bool(t.get("skip"))
            notes[key(t["title"])] = note
    if headline_stale and out.get("headline"):
        post["ai_headline"], post["ai_intro"] = out["headline"], out.get("intro") or ""
        post["ai_picks"] = [p for p in (out.get("picks") or []) if p.get("title")]
        post["ai_headline_for"] = top
    print("✅ AI: done")


def label(post, cfg):
    """Cheap one-time pass: adds a label and a properly capitalised name to older trends."""
    notes = post.get("notes", {})
    todo = [(k, n) for k, n in notes.items() if n.get("why") and not (n.get("subtopic") and n.get("display"))]
    if not todo:
        return
    lines = "\n".join(f"- {k} | {n.get('category')} | {n['why'][:200]}" for k, n in todo)
    prompt = f"""For each trend below, give a 1-3 word "subtopic" readers recognise (e.g. "NBA", "College basketball",
"Colombian soccer", "Arizona weather", "Stock market", "AI"), and "display": the trend written properly for a
headline with correct capitals (e.g. "Ayo Dosunmu", "Washington vs. USC", "Texas A&M basketball").
Return ONLY JSON inside <json></json>: [{{"title": "exact title", "subtopic": "...", "display": "..."}}]

{lines}"""
    print(f"🏷️  AI: labelling {len(todo)} older trend(s)...")
    for t in _ask(cfg, prompt, max_tokens=2000, search=False):
        n = notes.get(key(t.get("title", "")))
        if n is not None:
            n["subtopic"] = t.get("subtopic", "") or n.get("subtopic", "")
            n["display"] = t.get("display", "") or n.get("display", "")

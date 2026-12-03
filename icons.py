"""
Small line icons for each kind of story (our own drawings, so no copyright or trademark issues).
The AI picks one name from ICON_NAMES for every trend. Each icon is drawn on a 24x24 grid.
"""
from markupsafe import Markup

_P = {
    "basketball": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3v18M5.6 5.6c3 3 3 9.8 0 12.8M18.4 5.6c-3 3-3 9.8 0 12.8"/>',
    "football": '<ellipse cx="12" cy="12" rx="9.5" ry="5.5" transform="rotate(-45 12 12)"/><path d="M9.5 14.5l5-5M10.5 11.5l2 2M12.5 9.5l2 2M8.5 13.5l2 2"/>',
    "soccer": '<circle cx="12" cy="12" r="9"/><path d="M12 8.2l3.2 2.3-1.2 3.8h-4l-1.2-3.8zM12 3v5.2M15.2 10.5l5.3-1.7M14 14.3l3.3 4.4M10 14.3l-3.3 4.4M8.8 10.5L3.5 8.8"/>',
    "baseball": '<circle cx="12" cy="12" r="9"/><path d="M6.5 5c2 2.2 2 11.8 0 14M17.5 5c-2 2.2-2 11.8 0 14"/>',
    "hockey": '<path d="M7 3l6 13h6M13 16l-1.5 3H5"/><ellipse cx="17" cy="20" rx="3" ry="1.2"/>',
    "tennis": '<circle cx="12" cy="12" r="9"/><path d="M4.5 7.5c4 1.5 4 7.5 0 9M19.5 7.5c-4 1.5-4 7.5 0 9"/>',
    "racing": '<path d="M5 21V4M5 4h13l-2.5 4L18 12H5"/><path d="M9 4v8M13 4v8M5 8h13"/>',
    "golf": '<path d="M10 20V3l7 3.5-7 3.5"/><ellipse cx="10" cy="20" rx="5" ry="1.5"/>',
    "trophy": '<path d="M8 3h8v6a4 4 0 0 1-8 0zM8 5H4c0 3 1.5 4.5 4 4.5M16 5h4c0 3-1.5 4.5-4 4.5M12 13v4M8 21h8M9.5 17h5v4h-5z"/>',
    "weather": '<path d="M7 18h10a4 4 0 0 0 0-8 5.5 5.5 0 0 0-10.5 1.5A3.3 3.3 0 0 0 7 18z"/><path d="M17 3v1.5M21.5 7.5H20M20.2 4.3l-1 1"/>',
    "storm": '<path d="M7 15h10a4 4 0 0 0 0-8 5.5 5.5 0 0 0-10.5 1.5A3.3 3.3 0 0 0 7 15z"/><path d="M12.5 13l-2 4h3l-2 4"/>',
    "snow": '<path d="M12 2v20M3.3 7l17.4 10M3.3 17L20.7 7M9.5 4l2.5 2 2.5-2M9.5 20l2.5-2 2.5 2"/>',
    "money": '<circle cx="12" cy="12" r="9"/><path d="M15 9c-.5-1.2-1.7-2-3-2-1.7 0-3 1-3 2.5S10.3 12 12 12s3 1 3 2.5-1.3 2.5-3 2.5c-1.3 0-2.5-.8-3-2M12 5.5v13"/>',
    "stocks": '<path d="M3 20h18M4 16l5-5 4 3 7-8"/><path d="M15 6h5v5"/>',
    "business": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/>',
    "tech": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 9h6v6H9zM9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>',
    "ai": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM18.5 15l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z"/>',
    "phone": '<rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M11 18.5h2"/>',
    "gaming": '<path d="M7 8h10a4 4 0 0 1 4 4l.5 4a2 2 0 0 1-3.5 1.5L16 15H8l-2 2.5A2 2 0 0 1 2.5 16L3 12a4 4 0 0 1 4-4z"/><path d="M7 10.5v3M5.5 12h3M15.5 11h.01M17.5 13h.01"/>',
    "movie": '<rect x="3" y="9" width="18" height="12" rx="1.5"/><path d="M3 9l17-5 .9 3L4 12M7.5 7.7l2.2 2.8M12.5 6.2l2.2 2.9"/>',
    "tv": '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M8 21h8M9 2l3 4 3-4"/>',
    "music": '<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
    "celebrity": '<path d="M12 3l2.6 5.5 6 .8-4.4 4.2 1.1 6L12 16.6 6.7 19.5l1.1-6-4.4-4.2 6-.8z"/>',
    "politics": '<path d="M3 21h18M5 21V10M9.5 21V10M14.5 21V10M19 21V10M2.5 10h19L12 3z"/>',
    "law": '<path d="M12 3v18M7 21h10M5 7h14M5 7l-3 7a3.5 3.5 0 0 0 6 0zM19 7l-3 7a3.5 3.5 0 0 0 6 0z"/>',
    "science": '<path d="M9 3h6M10 3v6L4.5 19A1.5 1.5 0 0 0 6 21h12a1.5 1.5 0 0 0 1.5-2L14 9V3M7.5 15h9"/>',
    "space": '<path d="M12 2.5c3 2 4.5 5.5 4.5 9.5l-1.5 4h-6L7.5 12c0-4 1.5-7.5 4.5-9.5z"/><circle cx="12" cy="9.5" r="1.8"/><path d="M7.5 12L5 15v3l4-2M16.5 12l2.5 3v3l-4-2M10.5 19.5L12 22l1.5-2.5"/>',
    "health": '<path d="M20.5 8.5c0 5-8.5 11.5-8.5 11.5S3.5 13.5 3.5 8.5A4.3 4.3 0 0 1 12 6.2a4.3 4.3 0 0 1 8.5 2.3z"/><path d="M6 12h3l1.5-2.5 2 5 1.5-2.5h4"/>',
    "travel": '<path d="M10.5 21l1.5-6-5 1.5-2 2.5L3 18l3-3.5L3 11l2-1 4.5 2L15 6.5a2.1 2.1 0 0 1 3 3L12.5 15l2 4.5-1 2z"/>',
    "food": '<path d="M7 3v8M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10M17 3c-2 0-3 3-3 6v3h3v9"/>',
    "people": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14a6.5 6.5 0 0 1 3.5 6"/>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
}
ICON_NAMES = sorted(_P)

CATEGORY_ICON = {"Business": "money", "Tech": "tech", "Politics": "politics", "Sports": "trophy",
                 "Entertainment": "movie", "Weather": "weather", "Science": "science", "Other": "trend"}

_KEYWORDS = [  # used only for trends explained before icons existed
    ("basketball", ["basketball", "nba", "wnba"]), ("football", ["nfl", "football", "bowl"]),
    ("soccer", ["soccer", " fc ", "atlético", "atletico", "liga", "premier league", "ucl", "champions league"]),
    ("baseball", ["mlb", "baseball"]), ("hockey", ["nhl", "hockey"]),
    ("ai", [" ai ", "openai", "anthropic", "chatgpt", "claude", "gemini"]),
    ("tennis", ["tennis", "wimbledon", "us open", " atp", " wta"]),
    ("snow", ["snow", "winter"]), ("storm", ["storm", "flood", "hurricane", "tornado"]),
    ("weather", ["weather", "forecast", "nino", "niño"]), ("stocks", ["stock", "ipo", "shares", "nasdaq", "dow"]),
    ("gaming", ["gta", "game", "xbox", "playstation", "nintendo"]),
    ("music", ["concert", "album", "tour", "song"]), ("movie", ["movie", "film", "box office", "trailer"]),
]


def guess_icon(title, category, why=""):
    text = f" {title} {why} ".lower()
    for icon, words in _KEYWORDS:
        if any(w in text for w in words):
            return icon
    return CATEGORY_ICON.get(category or "", "trend")


def icon(name, size=24):
    path = _P.get(name) or _P["trend"]
    return Markup(f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                  f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{path}</svg>')

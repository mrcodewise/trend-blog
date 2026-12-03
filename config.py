"""
SETTINGS FOR YOUR TREND BLOG
Edit the values below, save, then run:  python build.py

Secret keys (Claude, YouTube) never go in this file, because it is public on GitHub.
  - On your computer: put them in config_local.py (ignored by Git).
  - On GitHub (the daily robot): add them as repository "Secrets" (README Part D).
"""
import os

SITE_NAME = "Why Trending Today"
SITE_TAGLINE = "What America is searching for today, and why it matters"
SITE_URL = "https://whytrendingtoday.com"

COUNTRY = "US"          # 2-letter country code: US, IN, GB, CA, AU ...
TOP_N = 5               # how many items per platform
TIMEZONE = "America/New_York"   # decides which day a post belongs to
LATIN_ONLY = True       # hide trends written in other alphabets (e.g. Korean, Arabic)
SHOW_PICKS = False      # show the "Content picks" (video ideas) box on the public site

# Google Analytics 4 "Measurement ID" (looks like G-ABC123XYZ). Leave "" until you have one.
GA_MEASUREMENT_ID = ""

# Google AdSense publisher ID (looks like ca-pub-1234567890123456). Leave "" until approved.
ADSENSE_CLIENT = ""

# Shown on the About / Contact pages (AdSense wants a real way to reach you).
OWNER_NAME = ""          # your name or pen name
CONTACT_EMAIL = ""       # e.g. hello@whytrendingtoday.com

# IndexNow: tells Bing (and Yahoo, DuckDuckGo results that use Bing) about new pages within minutes.
# Any 8-128 letters/numbers. Keep this one, or change it to your own.
INDEXNOW_KEY = "wtt5f3a8b2c1d4e6f7a9b0c2d3e4f5a6b7"

# AI writer: Claude explains why each trend is trending and writes the day's headline.
AI_ENABLED = True
CLAUDE_MODEL = "claude-sonnet-5-5"

# Secret keys: leave "" here (see the note at the top).
ANTHROPIC_API_KEY = ""
YOUTUBE_API_KEY = ""

try:  # values in config_local.py override the ones above
    from config_local import *  # noqa: F401,F403
except ImportError:
    pass

# On GitHub, the robot passes secrets in as environment variables.
for _name in ("ANTHROPIC_API_KEY", "YOUTUBE_API_KEY", "GA_MEASUREMENT_ID", "ADSENSE_CLIENT"):
    if os.environ.get(_name):
        globals()[_name] = os.environ[_name]

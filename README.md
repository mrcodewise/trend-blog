# Why Trending Today: a trend blog that updates itself

Each day, one command:
1. fetches today's top **Google** searches (automatic and free),
2. fetches the most popular **YouTube** videos (automatic, needs a free key),
3. adds the **X** and **Instagram** trends you type into `manual.json`,
4. builds a full blog website in the `site/` folder, with a home page, a page per day, an archive, an RSS feed, a sitemap and Google Analytics.

Then you upload the `site/` folder to Netlify (free), and your blog is live.

---

## Part A: Set up your computer (about 20 min, one time only)

### Step 1: Install Python
- Go to **python.org/downloads** and download the latest **Python 3**.
- **Windows:** in the installer, tick **"Add python.exe to PATH"** before clicking *Install Now*. This is important.
- **Mac:** run the installer, then also run *Install Certificates.command* from the Python folder in Applications.

### Step 2: Install VS Code
- Download it from **code.visualstudio.com** and install it.
- Open VS Code, click the **Extensions** icon on the left sidebar (four squares), search for **"Python"** and install the one by Microsoft.

### Step 3: Open this project
- Unzip `trend-blog.zip` somewhere easy, e.g. `Documents/trend-blog`.
- In VS Code: **File → Open Folder…** and choose the `trend-blog` folder.
- Open the terminal: **Terminal → New Terminal**. A command box appears at the bottom. You type all commands there.

### Step 4: Install the 2 libraries this project needs
Type the commands below, pressing Enter after each line.

**Windows:**
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
**Mac / Linux:**
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
You should now see `(.venv)` at the start of the terminal line. That means it worked.
> If Windows says "running scripts is disabled", run this once, then try again:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

---

## Part B: See it working (about 5 min)

### Step 5: Build with sample data (works without internet)
```
python build.py --sample --serve
```
Your browser opens **http://localhost:8000** showing the blog with a red "SAMPLE DATA" banner.
Press **Ctrl + C** in the terminal to stop the preview.

Now try it with **real** data:
```
python build.py --serve
```
The Google section fills with today's real trending searches, and the sample banner disappears.

---

## Part C: Make it yours (about 30 min)

### Step 6: (Optional) Get a free YouTube API key, so YouTube fills in automatically
1. Go to **console.cloud.google.com** and sign in with your Google account.
2. Click the project picker at the top, then **New Project**. Name it `trend-blog` and click **Create**.
3. In the search bar, type **"YouTube Data API v3"**, open it and click **Enable**.
4. Go to **APIs & Services → Credentials → Create credentials → API key**. Copy the key.
5. In VS Code, create a new file called **`config_local.py`** in the project folder containing:
   ```python
   YOUTUBE_API_KEY = "paste-your-key-here"
   ```
   (This file is kept out of GitHub so your key stays private.)
6. Run `python build.py --serve` again. The YouTube section now fills in automatically.

The free quota is far more than you need: each build uses about 1 unit.

### Step 6b: Add your Claude key, so the AI writes the explanations
1. Go to **console.anthropic.com**, sign up, add a little credit (about $5 lasts a long time) → **API Keys → Create Key**. Copy it.
2. In `config_local.py` (the same private file as step 6), add a second line:
   ```python
   ANTHROPIC_API_KEY = "paste-your-claude-key-here"
   ```
3. Run `python build.py --serve`. Each Google trend now has a short "why it's trending" explanation,
   and the big headline at the top is written for you.
4. To re-write an older day: `python build.py --ai-only --date 2026-12-01`, then `python build.py --no-fetch`.

### Step 7: Edit your settings
Open **`config.py`** and change:
- `SITE_NAME`: your blog or channel name
- `COUNTRY`: e.g. `"IN"` for India, `"GB"` for the UK
- `TOP_N`: how many items per platform

### Step 8: Add X and Instagram trends every day
X and Instagram have no free official trend feed, so you add those by hand (5 minutes a day):
- **X trends:** open **trends24.in**, choose your country and copy the top 5.
- **Instagram trends:** check the weekly lists on **later.com/blog/instagram-reels-trends**, **virlo.ai/instagram-trends** or the Reels tab in the Instagram app.

Open **`manual.json`**, set `"date"` to **today's date** (e.g. `"2026-12-03"`) and fill in the entries.
Everything in it is used only on that date, so an old headline never repeats.
Leave `headline` empty to let the AI write it. Each item looks like this:
```json
{"title": "Topic name", "stat": "50K posts", "summary": "One line on why it's trending.", "link": "https://..."}
```
You can also change `headline` (the big title at the top), `intro`, and `picks` (your content ideas).
Keep the "double quotes" and the commas between items. If you make a typo, `build.py` tells you which line has the problem.

---

## Part D: Go live on whytrendingtoday.com, updating itself every 2 hours (about 45 min, one time)

A free GitHub "robot" (GitHub Actions) runs `build.py` every 2 hours and publishes the site on
GitHub Pages. Your computer can be off. Each run adds the newest Google trends to the day's list,
so by evening the page shows the day's biggest stories, each explained by Claude.

### Step 9: Put the project on GitHub
0. First, move the robot's instructions into place. In the VS Code terminal, inside `D:\BLOG\trend-blog`:
   ```
   mkdir .github\workflows
   move _setup\daily.yml .github\workflows\daily.yml
   ```
1. Make a free account at **github.com** if you don't have one.
2. Top right **+ → New repository** → name it `trend-blog` → **Public** (free Pages needs public) → **Create repository**.
   Don't tick "Add a README".
3. In the VS Code terminal, inside `D:\BLOG\trend-blog`, run these lines one at a time
   (replace `YOUR-NAME` with your GitHub username):
   ```
   git init
   git add .
   git commit -m "First version"
   git branch -M main
   git remote add origin https://github.com/YOUR-NAME/trend-blog.git
   git push -u origin main
   ```
   A window asks you to sign in to GitHub the first time. Your keys stay private because
   `config_local.py` is listed in `.gitignore`.

### Step 10: Give the robot your keys (kept secret by GitHub)
On your repository page: **Settings → Secrets and variables → Actions → New repository secret**:
- Name `ANTHROPIC_API_KEY`, value: your Claude key → **Add secret**
- Name `YOUTUBE_API_KEY`, value: your YouTube key → **Add secret** (optional)

### Step 11: Turn on GitHub Pages, then run the robot once
1. **Settings → Pages → Build and deployment → Source: GitHub Actions**.
2. **Actions** tab → **Update the blog** (left) → **Run workflow** → **Run workflow**.
3. After about 2 minutes the run shows a green tick. Click it: the link under **deploy** is your live site
   (`https://YOUR-NAME.github.io/trend-blog/`) until the domain is connected.

If a run has a red cross, click it, open the red step and read the last lines. The usual fixes:
Pages source not set to GitHub Actions (step 11.1), or a secret name typed differently.

### Step 12: Connect whytrendingtoday.com
1. **Settings → Pages → Custom domain**: type `whytrendingtoday.com` → **Save**.
2. Log in where you bought the domain, open its **DNS** settings and add:
   - 4 records of type **A**, host/name `@`, values `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - 1 record of type **CNAME**, host/name `www`, value `YOUR-NAME.github.io`
   Delete any other A or CNAME records for `@` and `www` (often a "parked" page from the seller).
3. DNS can take from a few minutes to a few hours. When **Settings → Pages** shows the domain check is
   successful, tick **Enforce HTTPS**.

### Step 13: Turn on Google Analytics
1. **analytics.google.com** → create an account and a property "Why Trending Today" → **Web** →
   URL `whytrendingtoday.com` → copy the **Measurement ID** (`G-...`).
2. Paste it into `config.py` as `GA_MEASUREMENT_ID = "G-..."`. Also fill in `OWNER_NAME` and `CONTACT_EMAIL`.
3. Save, then in the terminal: `git add . ` → `git commit -m "Analytics"` → `git push`.
   The robot rebuilds the site within about a minute.
4. Open your site; **Reports → Realtime** in Analytics should show you.

### Step 14: Get found on Google
**search.google.com/search-console** → Add property → **Domain** → `whytrendingtoday.com` → add the TXT record
it shows at your DNS provider → **Verify** → **Sitemaps** → submit `sitemap.xml`.

### Step 15: Ads (later)
Apply at **adsense.google.com** once the site has a few weeks of pages. When approved, put your ID in
`config.py` as `ADSENSE_CLIENT = "ca-pub-..."` and push. That adds the ad code and the `ads.txt` file,
and updates the privacy page. In AdSense → **Privacy & messaging**, turn on the consent message for
visitors from Europe and the UK.

---

## Your daily routine (5 minutes, optional)
The site updates itself. If you want to add X / Instagram trends or your own headline:
1. Edit `manual.json` with today's date.
2. `python build.py --no-fetch --serve` to check it on your computer.
3. `git pull` then `git add manual.json` → `git commit -m "Today's picks"` → `git push`.
   (Always `git pull` first: the robot saves data to GitHub every 2 hours.)

## Commands cheat-sheet
| Command | What it does |
|---|---|
| `python build.py` | Fetch today's trends and build the site |
| `python build.py --serve` | Same, then open a preview in your browser |
| `python build.py --no-fetch` | Rebuild only (after editing manual.json) |
| `python build.py --sample` | Use offline sample data for testing |
| `python build.py --date 2026-11-24` | Make or update the post for a specific date |
| `python build.py --ai-only --date 2026-12-01` | Re-write the AI explanations for a saved day |

## Troubleshooting
- **`python` is not recognized** → reinstall Python and tick "Add to PATH" (Windows). On Mac use `python3`.
- **`No module named jinja2`** → you forgot to activate `.venv` (Step 4, 2nd line), or run `pip install -r requirements.txt`.
- **Google fetch failed** → check your internet connection. The build still finishes and keeps any earlier data.
- **YouTube fetch failed (403)** → the API isn't enabled in your Google project, or the key is wrong.
- **Port 8000 already in use** → close the other terminal that's still running the preview, or restart VS Code.

## Project files
```
trend-blog/
├── build.py          ← the main program (run this)
├── fetchers.py       ← gets Google + YouTube trends
├── ai_writer.py      ← Claude writes the explanations + headline
├── .github/workflows/daily.yml ← the robot that runs every 2 hours
├── config.py         ← your settings
├── manual.json       ← today's X / Instagram trends (you edit this)
├── templates/        ← the HTML layout of the pages
├── static/style.css  ← colours and fonts
├── sample/           ← test data for --sample
├── data/posts/       ← one saved file per day (your archive)
└── site/             ← the finished website (built by the robot on GitHub)
```

## Good to know
- Trends change by the hour, so each post is a snapshot of when you ran it.
- Don't copy other creators' videos or posts onto your site. Link to them and write your own one-line summary, as this template does.

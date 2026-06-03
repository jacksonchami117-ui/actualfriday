# 🚗 CarRadar

A **deal radar** that watches the web for cheap **Toyotas & Subarus in NSW** and
pings your phone the moment a good one appears — so you're first to message the
seller. It does **not** buy or bid. It finds, filters, and alerts.

> **You** work out the profit. **CarRadar** makes sure you never miss the car.

---

## What it does

```
every few minutes, for each source:
  fetch listings → filter (make/price/NSW) → drop the junk (blocklist)
    → is it NEW or did the price DROP? → tag WHY it matters
      → (optional) AI reads the photos → 📲 ping you on Telegram + email
```

### The smart bit — it tags *why* a car matters

| Tag | Meaning | Why you care |
|-----|---------|--------------|
| 🔥 `HOT` | a fast-flipping model (Corolla, Hilux, Forester…) | sells in days |
| 💸 `KEEN` | seller-desperation language ("must sell", "moving overseas") | takes lowballs |
| 👻 `OVERLOOKED` | misspelled make / no photos / no year | invisible to other buyers = no competition |
| 📉 `PRICEDROP` | seller just dropped the price | their patience is running out — pounce |

### 🤖 AI photo reader
For tagged cars, Claude looks at the listing photos and reports **condition (1–5),
visible damage, rust, and whether the photos actually match the listing** — so you
can skip the trap cars without a 40-minute drive. (Subaru rust + AWD tyres get
extra scrutiny.)

### 📊 Deal scoring — "can I make money on this?"
Every car gets scored (`carradar/scoring.py`, built from [`docs/RESEARCH.md`](docs/RESEARCH.md)):
- **Hard-rejects** the flip-killers — rear/structural damage, deployed airbags,
  statutory write-offs — *before* it even spends money on the AI photo read.
- **Estimates parts cost** (your labour is free) from real Pick-A-Part wrecker
  prices + damage cues in the listing/photos.
- **Flags model traps** — Subaru EJ head gasket / CVT / oil use, Toyota oil burners,
  repairable write-offs (can't re-register in NSW), unregistered cars.
- **Stacks NSW costs** (stamp duty + transfer + slip + detailing + selling) and, when
  a resale baseline matches, shows **est. profit + ROI** and tags it `DEAL` vs `WATCH`.

### ✉️ One-tap message (compliant, not automated)
Research was clear: **auto-messaging sellers breaks Facebook/Gumtree ToS and gets
accounts banned.** So instead, each alert includes a **ready-to-send draft** ("Hi,
is the 2008 Toyota Corolla still available? …") and an **"Open listing" button** —
*you* tap and send from your own account. Same speed edge, zero ban risk.

---

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env          # then fill in your secrets (see below)

# see it work right now, no setup, prints to your terminal:
python -m carradar.runner --once --dry-run

# run for real, watching forever:
python -m carradar.runner
```

On first run the built-in **`sample`** source proves the whole loop end-to-end
(no network needed). Turn it off in `config.yaml` once your real sources are live.

### Secrets (`.env`)
- **`ANTHROPIC_API_KEY`** — for the AI photo reader ([console.anthropic.com](https://console.anthropic.com))
- **Telegram** — message **@BotFather** → `/newbot` → paste the token. Message your
  bot once, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` to get your chat id.
- **Email** (optional) — SMTP creds (Gmail needs an "App Password").
- **`EBAY_APP_TOKEN`** (optional) — for the eBay source ([developer.ebay.com](https://developer.ebay.com)).

### Tune your hunt — `config.yaml`
Set your `makes`, `max_price`, `states`, the `blocklist` (junk to skip),
`hot_models`, `desperation_phrases`, and which `sources` are on. All plain English,
all yours to edit.

---

## Sources & the anti-bot reality

| Source | Status | Notes |
|--------|--------|-------|
| `sample` | ✅ built-in | demo data, proves the loop |
| `ebay` | ✅ reliable | official Browse API — won't break or get blocked |
| `gumtree` | ✅ browser | private sellers; **403s plain HTTP**, so uses Playwright |
| `carsales` | ✅ browser | biggest AU marketplace, lots of private sub-$5k |
| `pickles` | ✅ browser | NSW auction house — public salvage/general search |
| `grays` | ✅ browser | online auctions (ex-fleet, repo, salvage) |
| `slattery` | ✅ browser | government/fleet disposal, often cheap |
| `facebook` | ⚠️ browser + login | the holy grail; needs a saved session, fragile |

All six browser sources share one engine (`sources/browser.py` +
`sources/html_extract.py`): they try **schema.org JSON-LD** first, then fall back
to **listing-card links**. Adding a site is usually a 5-line subclass.

**Heads up:** consumer sites actively block bots. Browser scraping works but is
fragile and must stay gentle — that's why the intervals in `config.yaml` are
conservative. Enable them:

```bash
pip install playwright && playwright install chromium
# then flip the sources you want to enabled: true in config.yaml,
# and paste in your own NSW-scoped search URLs (Toyota/Subaru, price cap)
```

### Facebook Marketplace (the hard one)
Login-walled, so capture a session once:
```bash
python scripts/fb_login.py      # opens a browser; log in by hand
# saves fb_session.json -> referenced by sources.facebook.session_file
```
Expect to re-run it if Facebook logs the session out.

---

## Daily digest
On top of live pings, get a once-a-day summary of everything found:
```bash
python -m carradar.runner --digest                # last 24h, via Telegram + email
python -m carradar.runner --digest --digest-hours 12 --dry-run
```

## Running it 24/7

CarRadar only alerts while it's running, so put it on an always-on box:
- a **$5/month VPS** (DigitalOcean/Vultr) — recommended, set & forget
- a **Raspberry Pi / old laptop** at home

Ready-made systemd units are in [`deploy/`](deploy/):
```bash
sudo cp deploy/carradar.service /etc/systemd/system/
sudo systemctl enable --now carradar          # live radar, auto-restarts
journalctl -u carradar -f                      # watch it work

# optional 7am digest:
sudo cp deploy/carradar-digest.* /etc/systemd/system/
sudo systemctl enable --now carradar-digest.timer
```
(Or just keep `python -m carradar.runner` alive in `screen`/`tmux`, or run
`--once` from cron.)

---

## Adding a new source

Create `carradar/sources/yoursite.py` with a class exposing `name`, `requires_auth`,
and a `fetch()` that yields `Listing` objects (use the helpers in `sources/base.py`
to parse price/odometer/year). Register it in `sources/registry.py`. Done — every
filter, tag, the AI reader, dedupe, and alerts apply automatically.

---

## Project layout

```
carradar/
  runner.py            # CLI entry point + scheduler loop + --digest
  pipeline.py          # fetch→filter→store→tag→AI→alert
  filters.py           # the smart signals (HOT/KEEN/OVERLOOKED)
  models.py            # canonical Listing
  storage.py           # SQLite: dedupe + price history
  config.py            # config.yaml + .env loader
  sources/
    base.py            # parse helpers + Source protocol
    browser.py         # shared Playwright engine
    html_extract.py    # JSON-LD + card extraction (unit-tested)
    sample.py gumtree.py carsales.py pickles.py grays.py slattery.py
    facebook.py ebay.py registry.py
  enrich/photo_ai.py   # 🤖 Claude photo reader
  notify/              # telegram / email / console / digest
scripts/fb_login.py    # capture a Facebook session
deploy/                # systemd service + daily-digest timer
tests/                 # pytest — 23 tests
config.yaml            # your hunting rules
```

## ⚠️ A note on flipping legally in NSW
If you sell **more than 4 vehicles in 12 months** you legally need a **Motor Dealer
Licence** (NSW Fair Trading). And scraping some sites is against their ToS — keep
polling gentle and prefer official APIs (like eBay's). CarRadar is a finding tool;
how you act on it is on you.

## Tests
```bash
python -m pytest -q
```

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
| `gumtree` | ⚠️ needs a browser | Gumtree **403s plain requests**, so it drives headless Chromium via Playwright |
| Carsales / Pickles / Grays / Slattery / Facebook | 🔜 planned | drop-in adapters — same interface as `gumtree.py` |

**Heads up:** consumer sites (Gumtree, Facebook) actively block bots. Browser-based
scrapers work but are fragile and need gentle polling — that's why intervals in
`config.yaml` are conservative. To enable Gumtree:

```bash
pip install playwright && playwright install chromium
# then set sources.gumtree.enabled: true in config.yaml
```

---

## Running it 24/7

CarRadar only alerts while it's running, so put it on an always-on box:
- a **$5/month VPS** (DigitalOcean/Vultr) — recommended, set & forget
- a **Raspberry Pi / old laptop** at home

Then either keep `python -m carradar.runner` alive (systemd / `screen` / `tmux`),
or run `--once` on a cron schedule.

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
  runner.py            # CLI entry point + scheduler loop
  pipeline.py          # fetch→filter→store→tag→AI→alert
  filters.py           # the smart signals (HOT/KEEN/OVERLOOKED)
  models.py            # canonical Listing
  storage.py           # SQLite: dedupe + price history
  config.py            # config.yaml + .env loader
  sources/             # one file per site (base/sample/gumtree/ebay/...)
  enrich/photo_ai.py   # 🤖 Claude photo reader
  notify/              # telegram / email / console formatting
tests/                 # pytest — filters, storage, dedupe, pipeline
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

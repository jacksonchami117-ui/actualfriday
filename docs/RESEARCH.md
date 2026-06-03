# Research: How to tell if a cheap car is a profitable flip (NSW)

Fact-checked, multi-source research that drives CarRadar's scoring engine. Each
claim carries a confidence rating; weak/unverified items are flagged. **Not legal
advice** — verify the write-off and Spam Act points against the live official
pages before relying on them commercially.

## The decision the system makes

```
profit = realistic resale − purchase − PARTS (labour = $0)
                          − stamp duty − transfer − slip − detailing − selling
```

Positive profit + cheap damage + clean title = flip. The engine
(`carradar/scoring.py`) encodes the findings below.

---

## 1. Resale value

- **No free AU valuation API.** RedBook's API ("RTV", includes days-to-sell) is
  paid B2B, pricing gated. *(HIGH)* — https://commercial.redbook.com.au/products/pricing-and-valuations/
- **carsales "Value My Car"** is free, RedBook-powered (make/model/year/postcode/
  odometer; ignores condition); RedBook detailed report is **$33**. *(HIGH / MED-HIGH)*
  — https://www.carsales.com.au/car-valuations/ , https://www.redbook.com.au/valuation-report/
- **Days-to-sell (AADA/AutoGrab — strongest data):** market avg **~47 days**
  (Dec 2025); **Corolla ~40 (faster than market), Camry ~49** (2023, all
  model-years); Corolla a consistent **top-3** used model. *(HIGH)*
  — https://www.aada.asn.au/december-2025-air/ ,
  https://www.carexpert.com.au/car-news/australian-used-car-sales-figures-revealed-for-the-first-time
- **"Sell 5–15% below asking"** — blog-only, no primary data. *(LOW)* Verify vs
  real sold comps. 2025 market is soft/oversupplied (a buyer's market). *(MED)*
- **No credible AU Subaru** resale/velocity data exists — US figures don't transfer. *(gap)*

→ **Build:** estimate resale from live AU comps; apply a tunable asking→sold
discount; trust Corolla/Camry estimates more than Subaru. `resale_baselines` in
`config.yaml` are placeholders to calibrate.

## 2. Parts cost (labour = $0)

**Cheap bolt-on "green" zone — Pick-A-Part used prices (direct-fetched, the
cleanest data here)** *(HIGH)* — https://www.pick-a-part.com.au/price-list/

| Part | AUD | Part | AUD |
|---|---|---|---|
| Front bumper | 86 | Front door | 102 |
| Rear bumper | 65 | Headlight | 69 |
| Bonnet | 115 | Side mirror | 31 |
| Guard/fender | 84 | | |

**Kill-list — model-specific big-ticket faults** *(MED, forum/specialist quotes)*:
- Subaru **EJ25 head gasket** ~$1.5–4k — Whirlpool/Liberty forums, AllDrive Subaroo
- Subaru **CVT** ~$4.5–8k (one quote $11k); used ~$2.5–4.5k — autoexpert.com.au
- Subaru **FB20/FB25 oil consumption** (2011–14) — SB 02-145-13
- Toyota **1ZZ-FE oil burn** (Corolla ~’98–’04); **2AZ-FE** (’07–’09 Camry/RAV4)

**Structural kill-list** *(HIGH mechanism; $ US-indicative)*:
- **Deployed airbags** wreck multiple single-use parts (modules + clockspring +
  pretensioners + dash); commonly $1–5k+, often > car value.
  — https://cartreatments.com/airbag-replacement-cost/
- **Structural/frame/rear-end** = 20–50% diminished value even repaired.
  — https://www.auto-praise.com/structural-damage-car-value-impact/

*Not pinned:* new-aftermarket panel $, battery/tyres/brake $ — don't hard-code.

## 3. Reading damage from photos + salvage law

**Photos CAN flag** *(HIGH)*: panel-gap unevenness (best collision tell),
mismatched paint/overspray (repaint), rust, lit SRS light (airbags disabled —
cheap if sensor/clockspring, avoid if deployed; missing airbag behind intact
cover = scam). **Photos CANNOT clear structural/frame damage** — needs physical
inspection. → AI must be conservative; rear/structural cues = reject.
— https://www.bumper.com/car-advice/buying/car-exterior-inspection/ ,
https://shunauto.com/article/how-to-look-for-structural-damage-on-a-car

**NSW write-off law (officially confirmed):**
- **Statutory write-off = parts/scrap only, NEVER re-registrable in Australia.**
  *(HIGH)* — https://www.pickles.com.au/faq/salvage ,
  https://financialrights.org.au/factsheet/written-off-vehicles/
- **NSW repairable write-offs (RWO) from ~Feb 2011 generally CANNOT be
  re-registered** — only narrow exemptions (mainly unchanged ownership / hail /
  high-value / enthusiast). Re-reg needs **Authorisation to Repair + AUVIS blue
  slip + TfNSW VIIU report.** *(HIGH)* —
  https://www.service.nsw.gov.au/transaction/apply-re-register-written-vehicle
- A **clear WOVR/PPSR does NOT mean undamaged** (misses minor/private repairs). *(HIGH)*

→ **Build:** salvage = parts-out / interstate play, not a clean NSW resale flip.
Hard-flag statutory (parts-only) vs repairable (can't register in NSW).

## 4. Quick-flip signals (Gumtree / Facebook)

Mechanisms well-corroborated *(MED)*; numbers weak.
- **Desperation keywords** ("must sell", "moving", "deceased estate", "no time
  wasters") → lowball-friendly sellers. — AutoTempest, ExoticCarHacks
- **Misspelled listings** are systematically under-discovered (whole ecosystem of
  typo-search tools confirms the effect). Caveat: eBay-centric, FB/Gumtree
  unproven. — https://lurkmor.com/blog/ebay-misspelled-listings-deals
- **Poor/no photos & vague titles** depress price + visibility (~50–80% fewer views).
- **Speed-to-contact is decisive** — but the viral figures ("45 seconds", "12
  buyers/hour", "10–20 leads/day") **all trace to one tool vendor** → *(LOW, anecdote)*.
- **No public AU sale-velocity data** — build our own by logging relist/removal times.

## 5. Auto-messaging sellers — verdict: DON'T (notify-then-you-send)

- **Meta ToS** bans automated access, anti-bot circumvention, and spam; breach →
  **account permanently disabled.** *(HIGH, direct quotes)* — https://www.facebook.com/terms ,
  https://www.facebook.com/legal/automated_data_collection_terms
- Auto-message bots are **actively detected & banned**; even vendors avoid
  on-platform auto-messaging. *(MED)*
- **Gumtree ToS** bans scrapers/automated access and harvesting contact details. *(MED-HIGH)*
- **Legality:** scraping public pages isn't inherently illegal in AU *(HIGH)*; a
  genuine enquiry about the seller's *own* listing is generally **not Spam-Act
  spam** *(MED)*. Risk rises if you bypass technical protections *(MED-HIGH)* or
  mishandle personal data under the Privacy Act *(HIGH)*. **But ToS breach alone
  nukes the account** — fatal regardless of legality.
  — https://sprintlaw.com.au/articles/is-data-scraping-legal-in-australia/ ,
  https://www.acma.gov.au/avoid-sending-spam

→ **Build:** dropped auto-messaging. The alert carries a **pre-drafted one-tap
message** + an "Open listing" button; **you** send it from your own account.
Same "be first" edge, zero ban risk.

---

## Confidence summary
- **Solid:** write-off law, Meta/Gumtree ToS, Pick-A-Part prices, AADA days-to-sell.
- **Directional (don't hard-code):** asking→sold %, US repair-cost/value-loss $, Subaru fault $.
- **Not credible as data:** viral "seconds-to-sell / leads-per-day" stats.
- **No AU data exists:** Subaru resale/velocity, Gumtree/FB sale speed.

## Flagged for final verification
- TfNSW light-vehicle write-off policy PDF (exemptions + statutory thresholds) — 403 on fetch.
- Manheim RWO-regulations wording (page didn't render).
- Live Gumtree **AU** terms (read via mirror/search, not the live AU page).
- ACMA / Spam Act page bodies (search-summary only).

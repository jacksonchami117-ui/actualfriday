"""Deal-scoring engine — decides if a car is a flip.

Encodes the research findings (see docs/RESEARCH.md):
  - PARTS baseline from Pick-A-Part self-serve wrecker prices (labour = $0).
  - HARD REJECT structural/rear hits, deployed airbags, statutory write-offs
    (the flip-killers the owner explicitly wants to avoid).
  - FLAG the model-specific big-ticket traps (Subaru EJ head gasket / CVT /
    oil use; Toyota oil burners) and NSW repairable-write-off / unregistered.
  - NSW on-road costs: stamp duty 3% (<= $45k), transfer, slip, detailing, sell.

Resale is estimated from rough per-model baselines in config.yaml — these are
PLACEHOLDERS to tune against live carsales/Gumtree comps (no free AU valuation
API exists). Profit is only shown when a baseline matches; otherwise the engine
still gives you the cost stack + reject/flag, which is the real decision aid.
"""
from __future__ import annotations

from .models import DealScore, Listing

# --- researched constants ----------------------------------------------------

# Used panel prices, AUD — Pick-A-Part self-serve (docs/RESEARCH.md, Claim 1).
PARTS_USED = {
    "front bumper": 86, "rear bumper": 65, "bumper": 80, "bonnet": 115,
    "guard": 84, "fender": 84, "door": 102, "headlight": 69, "head light": 69,
    "mirror": 31, "tail light": 45, "taillight": 45, "grille": 40,
    "windscreen": 350, "windshield": 350,
}

# Consumables: cue -> (label, AUD parts-only).
CONSUMABLES = {
    "needs battery": ("battery", 150), "flat battery": ("battery", 150),
    "needs tyres": ("4 tyres", 600), "bald tyres": ("4 tyres", 600),
    "new tyres needed": ("4 tyres", 600), "new tyres": ("4 tyres", 600),
    "needs service": ("service", 200), "needs a service": ("service", 200),
    "timing belt": ("timing belt kit", 300), "clutch": ("clutch kit", 600),
    "brakes": ("brake pads", 120), "needs brakes": ("brake pads", 120),
}

# Hard rejects — never alert (docs/RESEARCH.md, Claims 6,8,14 + write-off law).
STRUCTURAL_REJECT = ("structural", "chassis", "frame damage", "bent frame",
                     "rear end", "rear-end", "rear damage", "rear ended",
                     "twisted", "bent shell", "radiator support")
AIRBAG_REJECT = ("airbags deployed", "airbag deployed", "airbags gone",
                 "airbags out", "srs deployed", "airbags blown")
STAT_WRITEOFF = ("statutory write", "stat write off", "stat write-off",
                 "statutory write-off")


def nsw_stamp_duty(price: float | None) -> float:
    """NSW motor-vehicle stamp duty: 3% up to $45k, then $1,350 + 5% over."""
    if not price:
        return 0.0
    if price <= 45000:
        return round(price * 0.03, 2)
    return round(1350 + (price - 45000) * 0.05, 2)


def hard_reject(text: str) -> str | None:
    low = text.lower()
    for kw in STRUCTURAL_REJECT:
        if kw in low:
            return f"structural/rear damage ('{kw}')"
    for kw in AIRBAG_REJECT:
        if kw in low:
            return f"airbags deployed ('{kw}')"
    for kw in STAT_WRITEOFF:
        if kw in low:
            return f"statutory write-off ('{kw}') — never registrable in AU"
    return None


def estimate_parts(listing: Listing) -> tuple[float, list[str]]:
    # Match longest phrases first and "consume" them, so a generic term like
    # "bumper" can't double-count after "front bumper" already matched.
    work = listing.text_blob.lower()
    total, found = 0.0, []
    for part, cost in sorted(PARTS_USED.items(), key=lambda kv: -len(kv[0])):
        if part in work:
            found.append(f"{part} ~${cost:.0f}")
            total += cost
            work = work.replace(part, " ")
    labels = lambda: [f.split(" ~")[0] for f in found]
    for cue, (label, cost) in sorted(CONSUMABLES.items(), key=lambda kv: -len(kv[0])):
        if cue in work and label not in labels():
            found.append(f"{label} ~${cost:.0f}")
            total += cost
            work = work.replace(cue, " ")
    # AI saw damage but the text was silent -> add a cosmetic buffer
    if listing.photo and listing.photo.visible_damage and total == 0:
        total += 250
        found.append("photo-detected damage buffer ~$250")
    return total, found


def risk_flags(listing: Listing) -> list[str]:
    low = listing.text_blob.lower()
    make = (listing.make or "").lower()
    flags = []
    if "subaru" in low or make == "subaru":
        if any(k in low for k in ("head gasket", "overheat", "coolant", "blown gasket")):
            flags.append("⚠ Subaru EJ head-gasket risk (~$1.5–4k)")
        if any(k in low for k in ("cvt", "shudder", "jerk", "transmission")):
            flags.append("⚠ Subaru CVT risk (up to ~$11k)")
        if "oil" in low:
            flags.append("⚠ Subaru FB oil-consumption risk")
    if any(k in low for k in ("burning oil", "oil consumption", "burns oil", "uses oil")):
        flags.append("⚠ oil consumption noted")
    if any(k in low for k in ("repairable write", "repairable writeoff", "rwo ", " rwo")):
        flags.append("⚠ repairable write-off — NOT re-registrable in NSW (parts/interstate)")
    if any(k in low for k in ("unregistered", "no rego", "unreg", "no registration")):
        flags.append("⚠ unregistered — needs blue slip (slip-fail risk)")
    return flags


def _econ(cfg) -> dict:
    defaults = dict(transfer_fee=175, inspection_slip=50, detailing=200,
                    selling_cost=150, min_profit=800, min_roi=0.20)
    sc = getattr(cfg, "scoring", None)
    if sc:
        for k in defaults:
            defaults[k] = getattr(sc, k, defaults[k])
    return defaults


def estimate_resale(listing: Listing, cfg) -> float | None:
    sc = getattr(cfg, "scoring", None)
    rb = getattr(sc, "resale_baselines", None) if sc else None
    if rb is None:
        return None
    model = (listing.model or "").lower()
    blob = listing.text_blob.lower()
    base = None
    for key, val in vars(rb).items():
        if key in model or key in blob:
            base = float(val)
            break
    if base is None:
        return None
    odo = listing.odometer or 0
    if odo > 250000:
        base *= 0.78
    elif odo > 200000:
        base *= 0.85
    elif odo > 150000:
        base *= 0.92
    return round(base, 0)


def score(listing: Listing, cfg) -> DealScore:
    text = listing.text_blob
    reason = hard_reject(text)
    if reason:
        return DealScore(verdict="reject", reject_reason=reason)

    econ = _econ(cfg)
    parts, breakdown = estimate_parts(listing)
    ds = DealScore(parts_estimate=parts, parts_breakdown=breakdown,
                   risk_flags=risk_flags(listing))

    price = listing.price or 0.0
    costs = {
        "purchase": round(price, 2),
        "parts": round(parts, 2),
        "stamp_duty": nsw_stamp_duty(listing.price),
        "transfer": econ["transfer_fee"],
        "slip": econ["inspection_slip"],
        "detailing": econ["detailing"],
        "selling": econ["selling_cost"],
    }
    ds.costs = costs
    ds.total_in = round(sum(costs.values()), 2)

    resale = estimate_resale(listing, cfg)
    ds.resale_estimate = resale
    if resale is not None and listing.price is not None:
        ds.profit = round(resale - ds.total_in, 2)
        ds.roi = round(ds.profit / ds.total_in, 3) if ds.total_in else None
        good = ds.profit >= econ["min_profit"] and (ds.roi or 0) >= econ["min_roi"]
        ds.verdict = "deal" if good else "watch"
    else:
        ds.verdict = "watch"
    return ds

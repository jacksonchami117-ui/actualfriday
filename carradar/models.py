"""Canonical data model. Every source normalises into a `Listing`."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class PhotoAnalysis:
    """What the AI photo reader saw."""
    condition_rating: int | None = None      # 1 = rough .. 5 = clean
    visible_damage: list[str] = field(default_factory=list)
    rust: bool | None = None
    matches_claim: bool | None = None         # do photos match the title/desc?
    confidence: float | None = None           # 0..1
    summary: str = ""
    model_used: str = ""
    error: str | None = None

    def as_line(self) -> str:
        if self.error:
            return f"AI photo read skipped ({self.error})"
        bits = []
        if self.condition_rating is not None:
            bits.append(f"condition {self.condition_rating}/5")
        if self.visible_damage:
            bits.append("damage: " + ", ".join(self.visible_damage))
        if self.rust:
            bits.append("rust visible")
        if self.matches_claim is False:
            bits.append("⚠ photos may not match listing")
        head = " · ".join(bits)
        return f"{head}\n{self.summary}".strip() if self.summary else head


@dataclass
class DealScore:
    """Output of the scoring engine — is this a flip, and the money behind it."""
    verdict: str = "watch"                 # deal | watch | reject
    reject_reason: str | None = None
    parts_estimate: float = 0.0
    parts_breakdown: list[str] = field(default_factory=list)
    costs: dict = field(default_factory=dict)
    total_in: float | None = None
    resale_estimate: float | None = None
    profit: float | None = None
    roi: float | None = None
    risk_flags: list[str] = field(default_factory=list)

    def as_line(self) -> str:
        if self.verdict == "reject":
            return f"❌ REJECT — {self.reject_reason}"
        head = [f"📊 {self.verdict.upper()}"]
        head.append(f"parts est ~${self.parts_estimate:,.0f}"
                    if self.parts_estimate else "no obvious damage parts")
        if self.total_in is not None:
            head.append(f"all-in ~${self.total_in:,.0f}")
        if self.profit is not None:
            roi = f" ({self.roi * 100:.0f}% ROI)" if self.roi is not None else ""
            head.append(f"est profit ~${self.profit:,.0f}{roi}")
        out = " · ".join(head)
        if self.parts_breakdown:
            out += "\n   parts: " + ", ".join(self.parts_breakdown)
        if self.risk_flags:
            out += "\n   " + "\n   ".join(self.risk_flags)
        return out


@dataclass
class Listing:
    source: str
    listing_id: str               # unique within a source
    url: str
    title: str = ""
    make: str | None = None
    model: str | None = None
    year: int | None = None
    price: float | None = None
    odometer: int | None = None
    location: str | None = None
    description: str = ""
    image_urls: list[str] = field(default_factory=list)
    posted_at: datetime | None = None
    raw: dict = field(default_factory=dict)

    # filled in by the pipeline ---------------------------------
    tags: list[str] = field(default_factory=list)
    desperation_phrases: list[str] = field(default_factory=list)
    photo: PhotoAnalysis | None = None
    deal: DealScore | None = None
    also_listed_on: list[str] = field(default_factory=list)

    @property
    def text_blob(self) -> str:
        return f"{self.title}\n{self.description}".strip()

    def dedupe_key(self) -> str:
        """Cross-source identity: the *same physical car* posted in several
        places collapses to one key (make|model|year|price-band|location)."""
        mk = (self.make or "").lower().strip()
        md = (self.model or "").lower().strip()
        yr = self.year or 0
        band = int(self.price // 250) if self.price else 0   # $250 buckets
        loc = (self.location or "").lower().strip()[:12]
        return hashlib.sha1(f"{mk}|{md}|{yr}|{band}|{loc}".encode()).hexdigest()

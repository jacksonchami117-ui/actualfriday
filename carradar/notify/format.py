"""Turn a Listing into the message text shared by all alert channels."""
from __future__ import annotations

from ..models import Listing

_TAG_EMOJI = {"HOT": "🔥", "KEEN": "💸", "OVERLOOKED": "👻", "PRICEDROP": "📉"}


def draft_message(l: Listing) -> str:
    """A ready-to-send buyer enquiry. Compliant: YOU send it from your own
    account (no automation) — see docs/RESEARCH.md on why auto-messaging is out.
    A genuine enquiry about the seller's own listing is not Spam-Act spam."""
    what = " ".join(str(x) for x in (l.year, l.make, l.model) if x) or "car"
    return (f"Hi, is the {what} still available? Genuinely keen — "
            f"happy to inspect and pay cash. Thanks!")


def headline(l: Listing, price_dropped: bool, old_price: float | None) -> str:
    tags = list(l.tags)
    if price_dropped and "PRICEDROP" not in tags:
        tags = ["PRICEDROP"] + tags
    badge = " ".join(_TAG_EMOJI.get(t, "") + t for t in tags)
    return f"🚗 {l.title}".strip() + (f"\n{badge}" if badge else "")


def body(l: Listing, price_dropped: bool, old_price: float | None) -> str:
    lines = [headline(l, price_dropped, old_price), ""]
    price = f"${l.price:,.0f}" if l.price is not None else "no price listed"
    if price_dropped and old_price:
        price += f"  (was ${old_price:,.0f})"
    lines.append(f"💰 {price}")
    if l.odometer:
        lines.append(f"📏 {l.odometer:,} km")
    if l.location:
        lines.append(f"📍 {l.location}")
    lines.append(f"🔗 {l.url}")
    lines.append(f"📡 source: {l.source}")
    if l.also_listed_on:
        lines.append(f"♻️ also seen on: {', '.join(l.also_listed_on)}")
    if l.desperation_phrases:
        lines.append(f"🗣️ seller said: \"{', '.join(l.desperation_phrases)}\"")
    if l.photo and (l.photo.summary or l.photo.error):
        lines.append(f"🤖 {l.photo.as_line()}")
    if l.deal:
        lines.append(l.deal.as_line())
    lines.append(f"✉️ Copy-send: {draft_message(l)}")
    return "\n".join(lines)

"""Turn a Listing into the message text shared by all alert channels."""
from __future__ import annotations

from ..models import Listing

_TAG_EMOJI = {"HOT": "🔥", "KEEN": "💸", "OVERLOOKED": "👻", "PRICEDROP": "📉"}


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
    return "\n".join(lines)

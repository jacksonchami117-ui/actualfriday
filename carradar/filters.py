"""The 'smart' layer: decide if a listing is worth a ping, and tag *why*.

Tags drive the alert priority and (optionally) whether we spend money on the
AI photo read. The signals here are the flipper's edge:
  HOT        - a fast-flipping model
  KEEN       - seller-desperation language detected
  OVERLOOKED - badly listed (misspelled make / no photos / no year) => low competition
  PRICEDROP  - seller just dropped the price
"""
from __future__ import annotations

import re

from .models import Listing

_YEAR_RE = re.compile(r"\b(19[7-9]\d|20[0-4]\d)\b")


def _text(l: Listing) -> str:
    return l.text_blob.lower()


def matches_criteria(l: Listing, cfg) -> bool:
    """Hard gate: make, price, location."""
    s = cfg.search
    blob = _text(l)

    makes = [m.lower() for m in s.makes]
    make = (l.make or "").lower()
    if make:
        if make not in makes:
            return False
    elif not any(m in blob for m in makes):
        return False

    if l.price is None:
        if not getattr(s, "include_no_price", True):
            return False
    else:
        if l.price < getattr(s, "min_price", 0):
            return False
        if s.max_price is not None and l.price > s.max_price:
            return False

    states = [st.lower() for st in getattr(s, "states", [])]
    if states:
        loc = (l.location or "").lower()
        hay = f"{loc} {blob}"
        if not any(st in hay for st in states):
            return False
    return True


def blocked(l: Listing, cfg) -> str | None:
    """Return the blocklist phrase that killed it, or None."""
    blob = _text(l)
    for phrase in getattr(cfg, "blocklist", []) or []:
        if phrase.lower() in blob:
            return phrase
    return None


def desperation(l: Listing, cfg) -> list[str]:
    blob = _text(l)
    return [p for p in (getattr(cfg, "desperation_phrases", []) or [])
            if p.lower() in blob]


def is_hot_model(l: Listing, cfg) -> bool:
    blob = _text(l)
    model = (l.model or "").lower()
    for hm in getattr(cfg, "hot_models", []) or []:
        if hm.lower() in model or hm.lower() in blob:
            return True
    return False


def overlooked_flags(l: Listing, cfg) -> list[str]:
    """Signals that other buyers' searches will skip this car."""
    flags = []
    blob = _text(l)
    for miss in getattr(cfg, "misspellings", []) or []:
        if miss.lower() in blob:
            flags.append(f"misspelled '{miss}'")
            break
    if not l.image_urls:
        flags.append("no photos")
    if l.year is None and not _YEAR_RE.search(blob):
        flags.append("no year listed")
    return flags


def build_tags(l: Listing, cfg) -> list[str]:
    """Attach tags + desperation phrases to the listing; return the tag list."""
    tags: list[str] = []
    if is_hot_model(l, cfg):
        tags.append("HOT")
    phrases = desperation(l, cfg)
    if phrases:
        tags.append("KEEN")
        l.desperation_phrases = phrases
    if overlooked_flags(l, cfg):
        tags.append("OVERLOOKED")
    l.tags = tags
    return tags

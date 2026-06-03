"""Adapter interface. Add a new site = add one subclass + register it."""
from __future__ import annotations

import re
from typing import Iterable, Protocol, runtime_checkable

from ..models import Listing


@runtime_checkable
class Source(Protocol):
    name: str
    requires_auth: bool

    def fetch(self) -> Iterable[Listing]:
        """Return the current crop of listings. Must not raise on network
        errors — log and yield nothing instead, so one bad source can't take
        down the whole radar."""
        ...


# --- small parsing helpers shared by adapters --------------------------------

_PRICE_RE = re.compile(r"\$?\s*([\d][\d,]*)(?:\.\d+)?")
_KM_RE = re.compile(r"([\d][\d,]*)\s*(?:km|kms|kilometres)", re.I)
_YEAR_RE = re.compile(r"\b(19[7-9]\d|20[0-4]\d)\b")
_MAKES = ("toyota", "subaru", "mazda", "hyundai", "holden", "ford", "nissan",
          "honda", "mitsubishi", "kia", "volkswagen", "bmw", "audi")


def parse_price(text: str) -> float | None:
    if not text:
        return None
    if re.search(r"\b(poa|contact|negotiable|offers?)\b", text, re.I) and "$" not in text:
        return None
    m = _PRICE_RE.search(text.replace(" ", ""))
    if not m:
        return None
    try:
        val = float(m.group(1).replace(",", ""))
        return val if val >= 100 else None     # ignore "$5" style noise
    except ValueError:
        return None


def parse_odometer(text: str) -> int | None:
    m = _KM_RE.search(text or "")
    if not m:
        return None
    try:
        return int(m.group(1).replace(",", ""))
    except ValueError:
        return None


def parse_year(text: str) -> int | None:
    m = _YEAR_RE.search(text or "")
    return int(m.group(1)) if m else None


def guess_make(text: str) -> str | None:
    low = (text or "").lower()
    for mk in _MAKES:
        if mk in low:
            return mk.title()
    return None

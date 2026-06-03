"""Turn a search-results HTML page into Listings.

Two strategies, tried in order:
  1. JSON-LD  — most AU car sites embed schema.org Vehicle/Car/Product blocks.
     Reliable and structured when present.
  2. Anchor cards — fall back to listing-detail links + nearby text.

Kept separate from the browser layer so it's unit-testable with fixture HTML.
"""
from __future__ import annotations

import json
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..models import Listing
from .base import guess_make, parse_odometer, parse_price, parse_year

_CAR_TYPES = {"car", "vehicle", "motorvehicle", "product", "individualproduct"}


def extract_jsonld(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    nodes: list[dict] = []
    for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = (tag.string or tag.get_text() or "").strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            continue
        _walk(data, nodes)
    return nodes


def _walk(node, out: list[dict]) -> None:
    if isinstance(node, dict):
        t = node.get("@type", "")
        types = t if isinstance(t, list) else [t]
        if any(str(x).lower() in _CAR_TYPES for x in types):
            out.append(node)
        for v in node.values():
            _walk(v, out)
    elif isinstance(node, list):
        for v in node:
            _walk(v, out)


def _offer_price(node: dict) -> float | None:
    off = node.get("offers")
    if isinstance(off, list):
        off = off[0] if off else None
    if isinstance(off, dict):
        p = off.get("price") or (off.get("priceSpecification") or {}).get("price")
        if p is not None:
            try:
                return float(re.sub(r"[^\d.]", "", str(p)) or 0) or None
            except ValueError:
                return None
    return None


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def listings_from_jsonld(nodes: list[dict], source: str, base_url: str) -> list[Listing]:
    out = []
    for node in nodes:
        name = (node.get("name") or "").strip()
        url = node.get("url") or node.get("@id") or ""
        if url and base_url:
            url = urljoin(base_url, url)
        if not (name or url):
            continue

        image = _first(node.get("image"))
        if isinstance(image, dict):
            image = image.get("url")
        imgs = [image] if isinstance(image, str) and image.startswith("http") else []

        brand = node.get("brand")
        make = brand.get("name") if isinstance(brand, dict) else brand
        make = make or guess_make(name)

        year = None
        if node.get("modelDate"):
            m = re.search(r"\d{4}", str(node["modelDate"]))
            year = int(m.group()) if m else None
        year = year or parse_year(name)

        odo = node.get("mileageFromOdometer")
        if isinstance(odo, dict):
            odo = odo.get("value")
        try:
            odo = int(re.sub(r"[^\d]", "", str(odo))) if odo else None
        except ValueError:
            odo = None

        lid = (url.split("?")[0].rstrip("/").split("/")[-1]) or name[:40]
        out.append(Listing(
            source=source, listing_id=lid, url=url, title=name[:140],
            make=str(make).title() if make else None, year=year,
            price=_offer_price(node), odometer=odo, description=name,
            image_urls=imgs, raw={"jsonld": True}))
    return out


def listings_from_cards(html: str, source: str, base_url: str,
                        link_substr: str) -> list[Listing]:
    soup = BeautifulSoup(html, "lxml")
    out, seen = [], set()
    for a in soup.select(f"a[href*='{link_substr}']"):
        href = a.get("href") or ""
        if link_substr not in href:
            continue
        key = href.split("?")[0]
        if key in seen:
            continue
        seen.add(key)

        container = a
        for _ in range(3):                       # climb to the card wrapper
            if container.parent is not None:
                container = container.parent
        text = " ".join(container.get_text(" ", strip=True).split())[:400]
        title = (a.get_text(" ", strip=True) or text)[:140]
        url = urljoin(base_url, href) if base_url else href
        lid = key.rstrip("/").split("/")[-1] or key
        out.append(Listing(
            source=source, listing_id=lid, url=url, title=title,
            make=guess_make(text), year=parse_year(text),
            price=parse_price(text), odometer=parse_odometer(text),
            description=text, raw={"href": href}))
    return out


def extract_listings(html: str, source: str, base_url: str,
                     link_substr: str) -> list[Listing]:
    """JSON-LD first; fall back to anchor cards."""
    ld = listings_from_jsonld(extract_jsonld(html), source, base_url)
    good = [l for l in ld if l.url or l.price]
    if good:
        return good
    return listings_from_cards(html, source, base_url, link_substr)

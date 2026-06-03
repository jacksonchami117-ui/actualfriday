"""eBay AU via the official Browse API — the reliable, ToS-friendly source.

Needs EBAY_APP_TOKEN in your environment (create an app at
https://developer.ebay.com). Unlike scraping, this won't break or get blocked.
"""
from __future__ import annotations

import logging
from typing import Iterable

import requests

from ..models import Listing
from .base import parse_odometer, parse_year

log = logging.getLogger("carradar.ebay")

_ENDPOINT = "https://api.ebay.com/buy/browse/v1/item_summary/search"
# eBay AU marketplace, category 9801 = Cars (passenger vehicles)
_HEADERS_BASE = {"X-EBAY-C-MARKETPLACE-ID": "EBAY_AU"}


class EbaySource:
    name = "ebay"
    requires_auth = True

    def __init__(self, conf, token: str = ""):
        self.queries = list(getattr(conf, "queries", []) or [])
        self.token = token

    def fetch(self) -> Iterable[Listing]:
        if not self.token:
            log.warning("EBAY_APP_TOKEN not set — skipping eBay source.")
            return
        headers = {**_HEADERS_BASE, "Authorization": f"Bearer {self.token}"}
        for q in self.queries:
            try:
                r = requests.get(
                    _ENDPOINT,
                    headers=headers,
                    params={"q": q, "category_ids": "9801", "limit": 50,
                            "filter": "itemLocationCountry:AU"},
                    timeout=20,
                )
                r.raise_for_status()
                for item in r.json().get("itemSummaries", []) or []:
                    yield self._to_listing(item)
            except Exception as e:                           # noqa: BLE001
                log.warning("eBay query %r failed: %s", q, e)

    def _to_listing(self, item: dict) -> Listing:
        title = item.get("title", "")
        price = None
        if isinstance(item.get("price"), dict):
            try:
                price = float(item["price"].get("value"))
            except (TypeError, ValueError):
                price = None
        loc = (item.get("itemLocation") or {})
        location = " ".join(filter(None, [loc.get("city"), loc.get("stateOrProvince")]))
        imgs = []
        if item.get("image", {}).get("imageUrl"):
            imgs.append(item["image"]["imageUrl"])
        return Listing(
            source=self.name,
            listing_id=str(item.get("itemId", "")),
            url=item.get("itemWebUrl", ""),
            title=title,
            year=parse_year(title),
            price=price,
            odometer=parse_odometer(title),
            location=location or "AU",
            description=title,
            image_urls=imgs,
            raw=item,
        )

"""Gumtree AU scraper.

Gumtree blocks plain HTTP requests (returns 403), so this adapter drives a
real headless browser via Playwright. Install it once with:

    pip install playwright
    playwright install chromium

If Playwright isn't installed, the adapter logs a hint and yields nothing —
it never crashes the radar. Selectors are best-effort; Gumtree changes its
markup periodically, so expect to nudge `_CARD_SEL` now and then.
"""
from __future__ import annotations

import logging
from typing import Iterable

from ..models import Listing
from .base import guess_make, parse_odometer, parse_price, parse_year

log = logging.getLogger("carradar.gumtree")

_CARD_SEL = "a[href*='/s-ad/']"          # listing links on a search page
_BASE = "https://www.gumtree.com.au"


class GumtreeSource:
    name = "gumtree"
    requires_auth = False

    def __init__(self, conf):
        self.search_urls = list(getattr(conf, "search_urls", []) or [])

    def fetch(self) -> Iterable[Listing]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            log.warning("Playwright not installed — `pip install playwright && "
                        "playwright install chromium` to enable Gumtree. Skipping.")
            return

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(
                user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/124.0 Safari/537.36"),
                locale="en-AU",
            )
            page = ctx.new_page()
            for url in self.search_urls:
                try:
                    yield from self._scrape_search(page, url)
                except Exception as e:                       # noqa: BLE001
                    log.warning("Gumtree scrape failed for %s: %s", url, e)
            browser.close()

    def _scrape_search(self, page, url: str) -> Iterable[Listing]:
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(2500)                          # let cards render
        cards = page.query_selector_all(_CARD_SEL)
        seen: set[str] = set()
        for card in cards:
            href = card.get_attribute("href") or ""
            if "/s-ad/" not in href or href in seen:
                continue
            seen.add(href)
            text = (card.inner_text() or "").strip()
            if not text:
                continue
            lid = href.rstrip("/").split("/")[-1]
            full_url = href if href.startswith("http") else _BASE + href
            yield Listing(
                source=self.name,
                listing_id=lid,
                url=full_url,
                title=text.split("\n")[0][:140],
                make=guess_make(text),
                year=parse_year(text),
                price=parse_price(text),
                odometer=parse_odometer(text),
                location="NSW",            # search URL is NSW-scoped
                description=text,
                raw={"href": href},
            )

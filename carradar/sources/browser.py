"""Shared Playwright base for every browser-scraped site.

A site adapter just sets `name`, `base`, `link_substr` and (for logged-in
sites) `requires_auth`. The heavy lifting — launching Chromium, loading each
search URL, and extracting listings — lives here. Never raises on failure:
logs and yields nothing so one broken site can't down the radar.

Needs Playwright:  pip install playwright && playwright install chromium
"""
from __future__ import annotations

import logging
import os
from typing import Iterable

from ..models import Listing
from .html_extract import extract_listings

log = logging.getLogger("carradar.browser")

_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


class BrowserSource:
    name = "browser"
    requires_auth = False
    base = ""
    link_substr = "/"
    default_location = "NSW"      # search URLs should be NSW-scoped
    wait_ms = 2500                # let SPA cards render

    def __init__(self, conf=None):
        self.search_urls = list(getattr(conf, "search_urls", []) or [])
        self.session_file = getattr(conf, "session_file", None)

    def fetch(self) -> Iterable[Listing]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            log.warning("Playwright not installed — `pip install playwright && "
                        "playwright install chromium` to enable %s. Skipping.",
                        self.name)
            return
        if self.requires_auth and not (self.session_file and os.path.exists(self.session_file)):
            log.warning("%s needs a saved session (%s) — run scripts/fb_login.py. "
                        "Skipping.", self.name, self.session_file)
            return

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx_kw = dict(user_agent=_UA, locale="en-AU")
            if self.requires_auth and self.session_file:
                ctx_kw["storage_state"] = self.session_file
            ctx = browser.new_context(**ctx_kw)
            page = ctx.new_page()
            for url in self.search_urls:
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=30000)
                    page.wait_for_timeout(self.wait_ms)
                    html = page.content()
                    for l in extract_listings(html, self.name, self.base, self.link_substr):
                        if not l.location:
                            l.location = self.default_location
                        yield l
                except Exception as e:                       # noqa: BLE001
                    log.warning("%s scrape failed for %s: %s", self.name, url, e)
            browser.close()

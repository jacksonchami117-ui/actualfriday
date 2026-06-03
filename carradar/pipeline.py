"""The radar loop for one pass of one source:
    fetch -> match -> blocklist -> store(new? dropped?) -> tag -> AI photo -> alert
"""
from __future__ import annotations

import logging

from . import filters, scoring
from .enrich import photo_ai
from .models import Listing
from .storage import Store

log = logging.getLogger("carradar.pipeline")


class ConsoleNotifier:
    """Always-on fallback so a freshly-cloned repo shows results immediately."""
    name = "console"
    configured = True

    def send(self, l: Listing, price_dropped: bool, old_price: float | None) -> bool:
        from .notify import format as fmt
        print("\n" + "=" * 60)
        print(fmt.body(l, price_dropped, old_price))
        print("=" * 60)
        return True

    def send_text(self, text: str) -> bool:
        print("\n" + "=" * 60)
        print(text)
        print("=" * 60)
        return True


class Pipeline:
    def __init__(self, cfg, store: Store, notifiers: list):
        self.cfg = cfg
        self.store = store
        self.notifiers = notifiers

    def _should_read_photos(self, l: Listing) -> bool:
        ai = getattr(self.cfg, "ai_photo", None)
        if not ai or not getattr(ai, "enabled", False):
            return False
        if getattr(ai, "only_for_tagged", True) and not l.tags:
            return False
        return bool(l.image_urls)

    def process(self, listing: Listing) -> str:
        """Run one listing through the pipeline. Returns a short outcome code."""
        if not filters.matches_criteria(listing, self.cfg):
            return "skip:nomatch"
        reason = filters.blocked(listing, self.cfg)
        if reason:
            return f"skip:blocked({reason})"

        is_new, price_dropped, old_price = self.store.upsert(listing)
        if not (is_new or price_dropped):
            return "skip:seen"

        scoring_on = getattr(getattr(self.cfg, "scoring", None), "enabled", True)
        # Cheap hard-reject BEFORE spending money on the AI photo read.
        if scoring_on:
            reason = scoring.hard_reject(listing.text_blob)
            if reason:
                return f"skip:reject({reason})"

        filters.build_tags(listing, self.cfg)
        listing.also_listed_on = self.store.other_listings_for(listing)

        if self._should_read_photos(listing):
            listing.photo = photo_ai.analyze(listing, self.cfg.ai_photo)

        if scoring_on:
            listing.deal = scoring.score(listing, self.cfg)

        sent = False
        for n in self.notifiers:
            if getattr(n, "configured", False):
                sent = n.send(listing, price_dropped, old_price) or sent
        self.store.mark_notified(listing)
        return "alert:dropped" if price_dropped else "alert:new"

    def run_source(self, source) -> dict:
        counts: dict[str, int] = {}
        try:
            listings = list(source.fetch())
        except Exception as e:                               # noqa: BLE001
            log.warning("source %s failed: %s", getattr(source, "name", "?"), e)
            return {"error": 1}
        for l in listings:
            outcome = self.process(l)
            key = outcome.split("(")[0]
            counts[key] = counts.get(key, 0) + 1
        return counts

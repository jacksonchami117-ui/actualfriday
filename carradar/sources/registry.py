"""Build the list of enabled sources from config."""
from __future__ import annotations

from .ebay import EbaySource
from .gumtree import GumtreeSource
from .sample import SampleSource


def build_sources(cfg):
    """Yield (source, interval_seconds) for every enabled source."""
    src_conf = getattr(cfg, "sources", None)
    if src_conf is None:
        return

    def conf_for(name):
        return getattr(src_conf, name, None)

    sample = conf_for("sample")
    if sample and getattr(sample, "enabled", False):
        yield SampleSource(sample), getattr(sample, "interval", 120)

    gum = conf_for("gumtree")
    if gum and getattr(gum, "enabled", False):
        yield GumtreeSource(gum), getattr(gum, "interval", 180)

    ebay = conf_for("ebay")
    if ebay and getattr(ebay, "enabled", False):
        yield EbaySource(ebay, token=cfg.env["ebay_app_token"]), getattr(ebay, "interval", 300)

"""Build the list of enabled sources from config."""
from __future__ import annotations

from .carsales import CarsalesSource
from .ebay import EbaySource
from .facebook import FacebookSource
from .grays import GraysSource
from .gumtree import GumtreeSource
from .pickles import PicklesSource
from .sample import SampleSource
from .slattery import SlatterySource

# name -> factory(conf, cfg) -> source
_BROWSER = {
    "gumtree": GumtreeSource,
    "carsales": CarsalesSource,
    "pickles": PicklesSource,
    "grays": GraysSource,
    "slattery": SlatterySource,
    "facebook": FacebookSource,
}


def build_sources(cfg):
    """Yield (source, interval_seconds) for every enabled source."""
    src_conf = getattr(cfg, "sources", None)
    if src_conf is None:
        return

    def enabled(conf):
        return conf is not None and getattr(conf, "enabled", False)

    def interval(conf, default):
        return getattr(conf, "interval", default)

    sample = getattr(src_conf, "sample", None)
    if enabled(sample):
        yield SampleSource(sample), interval(sample, 120)

    for name, cls in _BROWSER.items():
        conf = getattr(src_conf, name, None)
        if enabled(conf):
            yield cls(conf), interval(conf, 180)

    ebay = getattr(src_conf, "ebay", None)
    if enabled(ebay):
        yield EbaySource(ebay, token=cfg.env["ebay_app_token"]), interval(ebay, 300)

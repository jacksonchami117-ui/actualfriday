"""Built-in demo source — no network. Lets you watch the whole pipeline
(filter -> dedupe -> AI -> alert) run end-to-end before you wire up real
scrapers. Disable it in config.yaml once the real sources are live."""
from __future__ import annotations

from typing import Iterable

from ..models import Listing

_FIXTURES = [
    Listing(
        source="sample", listing_id="demo-1",
        url="https://example.com/demo-1",
        title="2008 Toyota Corolla Ascent — needs to go, quick sale",
        make="Toyota", model="Corolla", year=2008, price=2900,
        odometer=210000, location="Penrith NSW",
        description="Selling for mum, moving overseas so must sell this week. "
                    "Drives well, rego till March. No time wasters. First to see will buy.",
        image_urls=["https://example.com/demo-1.jpg"],
    ),
    Listing(
        source="sample", listing_id="demo-2",
        url="https://example.com/demo-2",
        title="Suburu forrester awd — cheap",   # misspelled on purpose => OVERLOOKED
        make="Subaru", model="Forester", year=2006, price=2500,
        odometer=240000, location="Newcastle NSW",
        description="Good little awd wagon. Some scratches. Bargain at this price.",
        image_urls=[],
    ),
    Listing(
        source="sample", listing_id="demo-3",
        url="https://example.com/demo-3",
        title="2015 BMW 320i — luxury sedan",   # wrong make => filtered out
        make="BMW", model="320i", year=2015, price=4800,
        location="Sydney NSW", description="Lovely car.",
    ),
    Listing(
        source="sample", listing_id="demo-4",
        url="https://example.com/demo-4",
        title="Toyota Camry 2010 — selling for parts, blown engine",  # blocklisted
        make="Toyota", model="Camry", year=2010, price=900,
        location="Wollongong NSW", description="Engine is gone, good for parts wrecking.",
    ),
]


class SampleSource:
    name = "sample"
    requires_auth = False

    def __init__(self, conf=None):
        pass

    def fetch(self) -> Iterable[Listing]:
        yield from _FIXTURES

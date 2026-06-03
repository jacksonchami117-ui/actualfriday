"""Grays — online auctions (ex-fleet, repo, salvage). Listing detail pages
live under /lot/. Use NSW-scoped category search URLs in config.yaml."""
from .browser import BrowserSource


class GraysSource(BrowserSource):
    name = "grays"
    base = "https://www.grays.com"
    link_substr = "/lot/"
    default_location = "NSW"
    wait_ms = 3000

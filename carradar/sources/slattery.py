"""Slattery Auctions — government/fleet disposal, often cheap. Lot detail
pages under /lot/."""
from .browser import BrowserSource


class SlatterySource(BrowserSource):
    name = "slattery"
    base = "https://www.slatteryauctions.com.au"
    link_substr = "/lot/"
    default_location = "NSW"
    wait_ms = 3000

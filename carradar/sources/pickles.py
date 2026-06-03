"""Pickles Auctions — major NSW auction house. Public salvage/general search
is scrapable; trade stock needs a dealer login (out of scope until you have
an MD licence + trade account)."""
from .browser import BrowserSource


class PicklesSource(BrowserSource):
    name = "pickles"
    base = "https://www.pickles.com.au"
    link_substr = "/used/item/"
    default_location = "NSW"
    wait_ms = 3500          # heavier page

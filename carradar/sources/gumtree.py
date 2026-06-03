"""Gumtree AU — private-seller listings. Blocks plain HTTP (403), so it runs
through the shared headless-browser base."""
from .browser import BrowserSource


class GumtreeSource(BrowserSource):
    name = "gumtree"
    base = "https://www.gumtree.com.au"
    link_substr = "/s-ad/"
    default_location = "NSW"

"""Carsales — the biggest AU marketplace, lots of private sellers in the
sub-$5k range. SPA + anti-bot, so it runs through the browser base.

Tip: build NSW-scoped search URLs on carsales.com.au (filter State = NSW,
Make = Toyota/Subaru, Price max) and paste them into config.yaml.
"""
from .browser import BrowserSource


class CarsalesSource(BrowserSource):
    name = "carsales"
    base = "https://www.carsales.com.au"
    link_substr = "/cars/details/"
    default_location = "NSW"

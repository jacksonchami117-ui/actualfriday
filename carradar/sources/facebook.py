"""Facebook Marketplace — the holy grail (most private bargains, least
competition) and the hardest: login-walled and aggressively anti-bot.

Requires a saved logged-in session. Create it once by running:

    python scripts/fb_login.py

which opens a real browser, lets you log in by hand, and saves the session
to `fb_session.json`. Point `sources.facebook.session_file` at that file.

Treat as best-effort: Facebook changes markup constantly and may challenge
the session. It fails soft (logs + yields nothing) rather than crashing.
"""
from .browser import BrowserSource


class FacebookSource(BrowserSource):
    name = "facebook"
    base = "https://www.facebook.com"
    link_substr = "/marketplace/item/"
    requires_auth = True
    default_location = "NSW"
    wait_ms = 4000

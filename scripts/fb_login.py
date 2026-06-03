"""One-time helper: capture a logged-in Facebook session for the Marketplace
source. Run it locally (it opens a real browser window):

    python scripts/fb_login.py

Log in by hand (handle any 2FA), then press Enter back in the terminal. Your
session is saved to fb_session.json — point sources.facebook.session_file at it.
Re-run if Facebook ever logs the session out.
"""
import sys


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Playwright not installed. Run: pip install playwright && "
                 "playwright install chromium")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(locale="en-AU")
        page = ctx.new_page()
        page.goto("https://www.facebook.com/login")
        input("\nLog in to Facebook in the browser window, then press Enter here... ")
        ctx.storage_state(path="fb_session.json")
        print("Saved fb_session.json — Facebook source is ready.")
        browser.close()


if __name__ == "__main__":
    main()

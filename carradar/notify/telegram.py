"""Telegram alerts — instant phone push with photo + price + tap-through link."""
from __future__ import annotations

import json
import logging

import requests

from ..models import Listing
from . import format as fmt

log = logging.getLogger("carradar.telegram")


class TelegramNotifier:
    name = "telegram"

    def __init__(self, token: str, chat_id: str, send_photo: bool = True):
        self.token = token
        self.chat_id = chat_id
        self.send_photo = send_photo

    @property
    def configured(self) -> bool:
        return bool(self.token and self.chat_id)

    def send_text(self, text: str) -> bool:
        if not self.configured:
            return False
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{self.token}/sendMessage",
                data={"chat_id": self.chat_id, "text": text,
                      "disable_web_page_preview": True},
                timeout=15,
            )
            r.raise_for_status()
            return True
        except Exception as e:                               # noqa: BLE001
            log.warning("Telegram digest send failed: %s", e)
            return False

    def _markup(self, l: Listing) -> str:
        """One-tap 'Open listing' button — you message the seller yourself."""
        return json.dumps({"inline_keyboard": [[
            {"text": "🔗 Open listing", "url": l.url}]]}) if l.url else ""

    def send(self, l: Listing, price_dropped: bool, old_price: float | None) -> bool:
        if not self.configured:
            return False
        text = fmt.body(l, price_dropped, old_price)
        markup = self._markup(l)
        try:
            if self.send_photo and l.image_urls:
                data = {"chat_id": self.chat_id, "photo": l.image_urls[0],
                        "caption": text[:1024]}
                if markup:
                    data["reply_markup"] = markup
                r = requests.post(
                    f"https://api.telegram.org/bot{self.token}/sendPhoto",
                    data=data, timeout=15)
                if r.ok:
                    return True
                # photo URL rejected (e.g. example.com) -> fall back to text
            data = {"chat_id": self.chat_id, "text": text,
                    "disable_web_page_preview": False}
            if markup:
                data["reply_markup"] = markup
            r = requests.post(
                f"https://api.telegram.org/bot{self.token}/sendMessage",
                data=data, timeout=15)
            r.raise_for_status()
            return True
        except Exception as e:                               # noqa: BLE001
            log.warning("Telegram send failed: %s", e)
            return False

"""Email alerts — a slower backup log of every match."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from ..models import Listing
from . import format as fmt

log = logging.getLogger("carradar.email")


class EmailNotifier:
    name = "email"

    def __init__(self, host, port, user, password, to_addr):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.to_addr = to_addr

    @property
    def configured(self) -> bool:
        return bool(self.host and self.user and self.password and self.to_addr)

    def _deliver(self, msg: EmailMessage) -> bool:
        try:
            with smtplib.SMTP(self.host, self.port, timeout=20) as s:
                s.starttls()
                s.login(self.user, self.password)
                s.send_message(msg)
            return True
        except Exception as e:                               # noqa: BLE001
            log.warning("Email send failed: %s", e)
            return False

    def send_text(self, text: str, subject: str = "[CarRadar] Daily digest") -> bool:
        if not self.configured:
            return False
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.user
        msg["To"] = self.to_addr
        msg.set_content(text)
        return self._deliver(msg)

    def send(self, l: Listing, price_dropped: bool, old_price: float | None) -> bool:
        if not self.configured:
            return False
        msg = EmailMessage()
        msg["Subject"] = f"[CarRadar] {l.title[:80]}"
        msg["From"] = self.user
        msg["To"] = self.to_addr
        msg.set_content(fmt.body(l, price_dropped, old_price))
        return self._deliver(msg)

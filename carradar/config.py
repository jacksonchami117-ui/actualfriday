"""Load config.yaml + .env into simple attribute-style objects."""
from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import yaml

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:  # python-dotenv optional at runtime
    pass


def _ns(obj):
    """Recursively turn dicts into attribute-accessible namespaces."""
    if isinstance(obj, dict):
        return SimpleNamespace(**{k: _ns(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return [_ns(v) for v in obj]
    return obj


class Config:
    def __init__(self, path: str | Path = "config.yaml"):
        with open(path, "r") as f:
            self._raw = yaml.safe_load(f) or {}
        for key, val in self._raw.items():
            setattr(self, key, _ns(val))

    # secrets come from the environment, never the yaml
    @property
    def env(self) -> dict:
        return {
            "anthropic_api_key": os.environ.get("ANTHROPIC_API_KEY", ""),
            "telegram_token": os.environ.get("TELEGRAM_BOT_TOKEN", ""),
            "telegram_chat_id": os.environ.get("TELEGRAM_CHAT_ID", ""),
            "smtp_host": os.environ.get("SMTP_HOST", ""),
            "smtp_port": int(os.environ.get("SMTP_PORT", "587") or 587),
            "smtp_user": os.environ.get("SMTP_USER", ""),
            "smtp_password": os.environ.get("SMTP_PASSWORD", ""),
            "email_to": os.environ.get("EMAIL_TO", ""),
            "ebay_app_token": os.environ.get("EBAY_APP_TOKEN", ""),
        }

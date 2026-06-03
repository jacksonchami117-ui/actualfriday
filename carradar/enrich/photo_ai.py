"""AI photo reader — Claude looks at the listing photos and reports condition,
visible damage, rust, and whether the photos actually match the listing.

Uses prompt caching on the (long, static) inspection brief so repeated calls
are cheap. Always degrades gracefully: any failure returns a PhotoAnalysis
with `error` set rather than raising.
"""
from __future__ import annotations

import json
import logging
import re

import requests

from ..models import Listing, PhotoAnalysis

log = logging.getLogger("carradar.photo_ai")

_MAX_BYTES = 4_500_000      # skip absurdly large images
_ALLOWED = {"image/jpeg", "image/png", "image/webp", "image/gif"}

# Static brief -> cached, so we only pay full input price for it once.
_BRIEF = """You are a sharp used-car inspector helping a NSW car flipper triage \
listings fast. You will see photos from a single online car listing, plus the \
seller's title and description. Toyotas and Subarus are the focus.

Judge ONLY from the photos. Be skeptical and concise. Watch for:
- panel damage, dents, accident repair, mismatched paint
- rust (esp. wheel arches, sills, boot floor) — a deal-killer at this price
- bald/mismatched tyres (Subaru AWD needs 4 matching)
- interior wear, warning lights on the dash if visible
- whether the car in the photos plausibly matches the make/model/year claimed

Return ONLY a JSON object, no prose, with exactly these keys:
{
  "condition_rating": int 1-5 (1=rough, 5=clean),
  "visible_damage": [short strings],
  "rust": true/false,
  "matches_claim": true/false,
  "confidence": float 0-1,
  "summary": "one tight sentence, flipper-to-flipper"
}"""


def _download(urls: list[str], limit: int) -> list[tuple[str, str]]:
    import base64
    out = []
    for u in urls[:limit]:
        try:
            r = requests.get(u, timeout=15)
            r.raise_for_status()
            ctype = r.headers.get("Content-Type", "").split(";")[0].strip().lower()
            if ctype not in _ALLOWED or len(r.content) > _MAX_BYTES:
                continue
            out.append((ctype, base64.standard_b64encode(r.content).decode()))
        except Exception as e:                               # noqa: BLE001
            log.debug("image download failed %s: %s", u, e)
    return out


def _extract_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else {}


def analyze(listing: Listing, cfg) -> PhotoAnalysis:
    if not getattr(cfg, "enabled", False):
        return PhotoAnalysis(error="disabled")

    import os
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        return PhotoAnalysis(error="no ANTHROPIC_API_KEY")
    if not listing.image_urls:
        return PhotoAnalysis(error="no images")

    try:
        import anthropic
    except ImportError:
        return PhotoAnalysis(error="anthropic not installed")

    images = _download(listing.image_urls, getattr(cfg, "max_images", 4))
    if not images:
        return PhotoAnalysis(error="no usable images")

    content = [{"type": "image",
                "source": {"type": "base64", "media_type": mt, "data": data}}
               for mt, data in images]
    content.append({"type": "text",
                    "text": f"Listing title: {listing.title}\n"
                            f"Description: {listing.description[:1500]}"})

    try:
        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model=getattr(cfg, "model", "claude-sonnet-4-6"),
            max_tokens=600,
            system=[{"type": "text", "text": _BRIEF,
                     "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": content}],
        )
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        data = _extract_json(text)
        return PhotoAnalysis(
            condition_rating=data.get("condition_rating"),
            visible_damage=data.get("visible_damage", []) or [],
            rust=data.get("rust"),
            matches_claim=data.get("matches_claim"),
            confidence=data.get("confidence"),
            summary=(data.get("summary") or "").strip(),
            model_used=getattr(cfg, "model", ""),
        )
    except Exception as e:                                   # noqa: BLE001
        log.warning("photo analysis failed: %s", e)
        return PhotoAnalysis(error=str(e)[:120])

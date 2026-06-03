"""Build the daily-digest message from recently-notified listings."""
from __future__ import annotations

import json


def build_digest(rows: list[dict], hours: int = 24) -> str:
    if not rows:
        return f"🚗 CarRadar — no new matches in the last {hours}h."
    lines = [f"🚗 CarRadar digest — {len(rows)} matches in the last {hours}h", ""]
    for r in rows[:40]:
        tags = " ".join(json.loads(r.get("tags") or "[]"))
        price = f"${r['price']:,.0f}" if r.get("price") is not None else "POA"
        loc = f" · {r['location']}" if r.get("location") else ""
        head = f"• {r['title'][:70]} — {price} [{r['source']}]{loc}"
        if tags:
            head += f"  {tags}"
        lines.append(head)
        lines.append(f"  {r['url']}")
    if len(rows) > 40:
        lines.append(f"...and {len(rows) - 40} more.")
    return "\n".join(lines)

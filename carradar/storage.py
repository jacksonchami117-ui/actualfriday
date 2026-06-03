"""SQLite store: remembers what we've seen so we only alert on NEW matches,
and tracks price history so we can fire a 'price dropped' alert."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import Listing, utcnow

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    source        TEXT NOT NULL,
    listing_id    TEXT NOT NULL,
    url           TEXT,
    title         TEXT,
    make          TEXT,
    model         TEXT,
    year          INTEGER,
    price         REAL,
    odometer      INTEGER,
    location      TEXT,
    description   TEXT,
    image_urls    TEXT,
    posted_at     TEXT,
    dedupe_key    TEXT,
    first_seen    TEXT,
    last_seen     TEXT,
    price_history TEXT,
    notified      INTEGER DEFAULT 0,
    tags          TEXT,
    PRIMARY KEY (source, listing_id)
);
CREATE INDEX IF NOT EXISTS idx_dedupe ON listings(dedupe_key);
"""


class Store:
    def __init__(self, db_path: str = "data/carradar.db"):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def upsert(self, l: Listing) -> tuple[bool, bool, float | None]:
        """Insert or update. Returns (is_new, price_dropped, old_price)."""
        now = utcnow().isoformat()
        row = self.conn.execute(
            "SELECT price, price_history FROM listings WHERE source=? AND listing_id=?",
            (l.source, l.listing_id),
        ).fetchone()

        if row is None:
            history = json.dumps([[now, l.price]]) if l.price is not None else "[]"
            self.conn.execute(
                """INSERT INTO listings
                   (source, listing_id, url, title, make, model, year, price,
                    odometer, location, description, image_urls, posted_at,
                    dedupe_key, first_seen, last_seen, price_history, notified, tags)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?)""",
                (l.source, l.listing_id, l.url, l.title, l.make, l.model, l.year,
                 l.price, l.odometer, l.location, l.description,
                 json.dumps(l.image_urls), l.posted_at.isoformat() if l.posted_at else None,
                 l.dedupe_key(), now, now, history, json.dumps(l.tags)),
            )
            self.conn.commit()
            return True, False, None

        old_price = row["price"]
        price_dropped = (
            old_price is not None and l.price is not None and l.price < old_price
        )
        history = json.loads(row["price_history"] or "[]")
        if l.price is not None and (not history or history[-1][1] != l.price):
            history.append([now, l.price])
        self.conn.execute(
            "UPDATE listings SET last_seen=?, price=?, price_history=? "
            "WHERE source=? AND listing_id=?",
            (now, l.price, json.dumps(history), l.source, l.listing_id),
        )
        self.conn.commit()
        return False, price_dropped, old_price

    def mark_notified(self, l: Listing) -> None:
        self.conn.execute(
            "UPDATE listings SET notified=1, tags=? WHERE source=? AND listing_id=?",
            (json.dumps(l.tags), l.source, l.listing_id),
        )
        self.conn.commit()

    def recent_notified(self, hours: int = 24) -> list[dict]:
        """Everything we alerted on in the last `hours` — for the digest."""
        from datetime import timedelta
        cutoff = (utcnow() - timedelta(hours=hours)).isoformat()
        rows = self.conn.execute(
            "SELECT source, title, price, url, location, tags, last_seen "
            "FROM listings WHERE notified=1 AND last_seen >= ? "
            "ORDER BY last_seen DESC",
            (cutoff,),
        ).fetchall()
        return [dict(r) for r in rows]

    def other_listings_for(self, l: Listing) -> list[str]:
        """Find the same car already seen on *other* sources (cross-post)."""
        rows = self.conn.execute(
            "SELECT source FROM listings WHERE dedupe_key=? AND NOT (source=? AND listing_id=?)",
            (l.dedupe_key(), l.source, l.listing_id),
        ).fetchall()
        return sorted({r["source"] for r in rows})

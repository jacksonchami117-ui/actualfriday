from carradar.models import Listing
from carradar.notify.digest import build_digest
from carradar.storage import Store


def test_empty_digest():
    assert "no new matches" in build_digest([], 24)


def test_digest_lists_cars():
    rows = [
        {"source": "gumtree", "title": "2008 Toyota Corolla", "price": 2900,
         "url": "http://x/1", "location": "Penrith NSW", "tags": '["HOT","KEEN"]'},
        {"source": "carsales", "title": "Subaru Forester", "price": None,
         "url": "http://x/2", "location": "Newcastle NSW", "tags": "[]"},
    ]
    text = build_digest(rows, 24)
    assert "2 matches" in text
    assert "Toyota Corolla" in text and "$2,900" in text
    assert "POA" in text                       # the price-less one
    assert "http://x/1" in text and "http://x/2" in text


def test_recent_notified_roundtrip(tmp_path):
    s = Store(str(tmp_path / "t.db"))
    l = Listing(source="gumtree", listing_id="1", url="http://x/1",
                title="Toyota Corolla", price=2900, make="Toyota",
                model="Corolla", year=2008, location="Penrith NSW",
                tags=["HOT"])
    s.upsert(l)
    s.mark_notified(l)
    rows = s.recent_notified(24)
    assert len(rows) == 1 and rows[0]["title"] == "Toyota Corolla"
    text = build_digest(rows, 24)
    assert "Toyota Corolla" in text

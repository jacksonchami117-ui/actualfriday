from carradar.models import Listing
from carradar.storage import Store


def L(price, lid="1", **kw):
    base = dict(source="s", listing_id=lid, url="u", make="Toyota",
                model="Corolla", year=2008, price=price, location="Penrith NSW")
    base.update(kw)
    return Listing(**base)


def test_new_then_seen(tmp_path):
    s = Store(str(tmp_path / "t.db"))
    is_new, dropped, old = s.upsert(L(2900))
    assert is_new and not dropped and old is None
    is_new, dropped, old = s.upsert(L(2900))
    assert not is_new and not dropped


def test_price_drop_detected(tmp_path):
    s = Store(str(tmp_path / "t.db"))
    s.upsert(L(2900))
    is_new, dropped, old = s.upsert(L(2500))
    assert not is_new and dropped and old == 2900


def test_price_rise_is_not_a_drop(tmp_path):
    s = Store(str(tmp_path / "t.db"))
    s.upsert(L(2900))
    _, dropped, _ = s.upsert(L(3200))
    assert not dropped


def test_cross_source_dedupe(tmp_path):
    s = Store(str(tmp_path / "t.db"))
    s.upsert(L(2900, lid="a", source="gumtree"))
    other = Listing(source="ebay", listing_id="b", url="u", make="Toyota",
                    model="Corolla", year=2008, price=2900, location="Penrith NSW")
    s.upsert(other)
    assert "gumtree" in s.other_listings_for(other)

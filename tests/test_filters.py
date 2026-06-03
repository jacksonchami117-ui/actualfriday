from carradar import filters
from carradar.models import Listing


def L(**kw):
    base = dict(source="t", listing_id="1", url="u")
    base.update(kw)
    return Listing(**base)


def test_make_and_price_match(cfg):
    assert filters.matches_criteria(
        L(make="Toyota", price=2900, location="Penrith NSW"), cfg)


def test_wrong_make_rejected(cfg):
    assert not filters.matches_criteria(
        L(make="BMW", price=2900, location="Sydney NSW"), cfg)


def test_over_price_cap_rejected(cfg):
    assert not filters.matches_criteria(
        L(make="Toyota", price=99999, location="NSW"), cfg)


def test_make_detected_from_text_when_field_missing(cfg):
    assert filters.matches_criteria(
        L(title="cheap toyota corolla", price=2500, location="nsw"), cfg)


def test_no_price_allowed_when_configured(cfg):
    assert filters.matches_criteria(
        L(make="Subaru", price=None, location="NSW"), cfg)


def test_blocklist_catches_parts(cfg):
    assert filters.blocked(
        L(title="Camry", description="selling for parts"), cfg) == "for parts"


def test_hot_model_tag(cfg):
    assert filters.is_hot_model(L(model="Corolla"), cfg)
    assert not filters.is_hot_model(L(model="Tarago"), cfg)


def test_desperation_detected(cfg):
    phrases = filters.desperation(
        L(description="must sell, moving overseas, quick sale"), cfg)
    assert "must sell" in phrases and "quick sale" in phrases


def test_overlooked_misspelling_and_no_photos(cfg):
    flags = filters.overlooked_flags(
        L(title="suburu forrester", image_urls=[]), cfg)
    assert any("misspelled" in f for f in flags)
    assert "no photos" in flags


def test_build_tags_combines_signals(cfg):
    l = L(model="Corolla", title="corolla quick sale", image_urls=[])
    tags = filters.build_tags(l, cfg)
    assert "HOT" in tags and "KEEN" in tags and "OVERLOOKED" in tags

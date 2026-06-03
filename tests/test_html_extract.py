from carradar.sources.html_extract import (extract_listings,
                                            listings_from_cards)

JSONLD_PAGE = """
<html><head>
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"ItemList","itemListElement":[
  {"@type":"Car","name":"2008 Toyota Corolla Ascent","url":"/cars/details/2008-toyota-corolla/SSE-AD-1",
   "brand":{"name":"Toyota"},"modelDate":"2008",
   "mileageFromOdometer":{"value":"210000"},
   "image":"https://img.example.com/a.jpg",
   "offers":{"@type":"Offer","price":"2900","priceCurrency":"AUD"}},
  {"@type":"Car","name":"2006 Subaru Forester","url":"/cars/details/2006-subaru-forester/SSE-AD-2",
   "brand":{"name":"Subaru"},
   "offers":{"@type":"Offer","price":"2500"}}
]}
</script></head><body></body></html>
"""

CARDS_PAGE = """
<html><body>
  <div class="card"><a href="/s-ad/penrith/cars/toyota-corolla-2008/12345">
     2008 Toyota Corolla — $2,900 210,000 km quick sale</a></div>
  <div class="card"><a href="/s-ad/newcastle/cars/subaru-forester/67890">
     Subaru Forester 2006 $2,500 240000 kms</a></div>
  <a href="/help/contact">not a listing</a>
</body></html>
"""


def test_jsonld_extraction():
    out = extract_listings(JSONLD_PAGE, "carsales", "https://www.carsales.com.au", "/cars/details/")
    assert len(out) == 2
    corolla = next(l for l in out if "Corolla" in l.title)
    assert corolla.price == 2900
    assert corolla.make == "Toyota"
    assert corolla.year == 2008
    assert corolla.odometer == 210000
    assert corolla.url.startswith("https://www.carsales.com.au/cars/details/")
    assert corolla.image_urls == ["https://img.example.com/a.jpg"]


def test_card_fallback_extraction():
    out = listings_from_cards(CARDS_PAGE, "gumtree", "https://www.gumtree.com.au", "/s-ad/")
    assert len(out) == 2                      # the /help/contact link is ignored
    titles = [l.title for l in out]
    assert any("Corolla" in t for t in titles)
    c = next(l for l in out if "Corolla" in l.title)
    assert c.price == 2900
    assert c.make == "Toyota"
    assert c.listing_id == "12345"
    assert c.url == "https://www.gumtree.com.au/s-ad/penrith/cars/toyota-corolla-2008/12345"


def test_extract_prefers_jsonld_then_falls_back():
    # no jsonld -> uses cards
    out = extract_listings(CARDS_PAGE, "gumtree", "https://www.gumtree.com.au", "/s-ad/")
    assert len(out) == 2

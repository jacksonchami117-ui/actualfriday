from carradar import scoring
from carradar.config import Config
from carradar.models import Listing, PhotoAnalysis
from carradar.notify.format import draft_message


def L(**kw):
    base = dict(source="t", listing_id="1", url="u")
    base.update(kw)
    return Listing(**base)


def cfg():
    return Config("config.yaml")


# --- stamp duty -------------------------------------------------------------

def test_stamp_duty_cheap_car():
    assert scoring.nsw_stamp_duty(3000) == 90.0       # 3%

def test_stamp_duty_none():
    assert scoring.nsw_stamp_duty(None) == 0.0


# --- hard rejects -----------------------------------------------------------

def test_reject_structural():
    assert scoring.hard_reject("clean car but has rear end damage")

def test_reject_airbags():
    assert scoring.hard_reject("cheap, airbags deployed in minor crash")

def test_reject_statutory_writeoff():
    r = scoring.hard_reject("statutory write-off, sold as is")
    assert r and "statutory" in r.lower()

def test_no_reject_clean():
    assert scoring.hard_reject("2008 Corolla, drives well, minor scratches") is None


# --- parts estimation -------------------------------------------------------

def test_parts_from_text():
    total, found = scoring.estimate_parts(
        L(description="needs front bumper and a headlight, plus new tyres"))
    assert total == 86 + 69 + 600
    assert any("front bumper" in f for f in found)

def test_parts_buffer_from_photo_only():
    l = L(description="great car", photo=PhotoAnalysis(visible_damage=["dent on door"]))
    total, found = scoring.estimate_parts(l)
    assert total == 250 and any("buffer" in f for f in found)


# --- risk flags -------------------------------------------------------------

def test_subaru_head_gasket_flag():
    flags = scoring.risk_flags(L(make="Subaru", description="slight overheat issue"))
    assert any("head-gasket" in f for f in flags)

def test_repairable_writeoff_flag():
    flags = scoring.risk_flags(L(description="repairable write-off, easy fix"))
    assert any("repairable write-off" in f.lower() for f in flags)


# --- full score -------------------------------------------------------------

def test_reject_verdict_short_circuits():
    ds = scoring.score(L(make="Toyota", model="Corolla", price=2000,
                         description="rear damage"), cfg())
    assert ds.verdict == "reject"

def test_clean_corolla_is_a_deal():
    ds = scoring.score(L(make="Toyota", model="Corolla", price=2900,
                         odometer=180000, description="drives well, rego till March"),
                       cfg())
    assert ds.verdict == "deal"
    assert ds.profit is not None and ds.profit > 800
    assert ds.costs["stamp_duty"] == 87.0
    assert ds.total_in == sum(ds.costs.values())

def test_expensive_car_is_watch_not_deal():
    # parts blow out the margin -> watch
    ds = scoring.score(L(make="Toyota", model="Corolla", price=4800,
                         odometer=260000,
                         description="needs front bumper, bonnet, clutch, 4 tyres"),
                       cfg())
    assert ds.verdict == "watch"
    assert ds.parts_estimate > 0


# --- compliant draft message ------------------------------------------------

def test_draft_message_uses_car_details():
    msg = draft_message(L(make="Toyota", model="Corolla", year=2008))
    assert "2008 Toyota Corolla" in msg and "still available" in msg

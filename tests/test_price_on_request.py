"""Camps whose stated policy is rates on request: sourced like any field, and labelled so."""

from __future__ import annotations

from campfinder.agent.tools import search_note
from campfinder.seed.import_real import build_rows, validate
from campfinder.services.price import NOT_POSTED, ON_REQUEST, price_label, weekly_price


def _record(**extra: object) -> dict:
    rec = {
        "slug": "on-request-camp", "name": "On Request Camp", "website_url": "https://example.org/camp",
        "city": "Providence", "state": "RI", "zip": "02903", "camp_type": "day", "season_year": 2027,
        **extra,
    }
    filled = [k for k in rec if k not in ("slug", "season_year")]
    rec["sources"] = [{"url": "https://example.org/camp", "checked": "2026-11-30", "fields": filled}]
    return rec


def test_label_says_rates_on_request_only_when_no_price_is_posted() -> None:
    assert price_label({"price_on_request": True}) == ON_REQUEST
    assert weekly_price({"price_on_request": True}) is None
    assert price_label({}) == NOT_POSTED
    assert price_label({"price_on_request": True, "price_per_week": 400}) == "$400/week"


def test_validator_needs_a_source_and_no_price() -> None:
    assert validate([("Providence, RI", _record(price_on_request=True))]) == []
    unsourced = _record(price_on_request=True)
    unsourced["sources"][0]["fields"].remove("price_on_request")
    assert any("price_on_request" in e for e in validate([("Providence, RI", unsourced)]))
    priced = _record(price_on_request=True, price_min=500, price_per="session")
    assert any("posts no price" in e for e in validate([("Providence, RI", priced)]))
    assert any("true or left out" in e for e in validate([("Providence, RI", _record(price_on_request="yes"))]))


def test_rows_default_to_false() -> None:
    plain, _, _ = build_rows([("Providence, RI", _record())])
    asked, _, _ = build_rows([("Providence, RI", _record(price_on_request=True))])
    assert plain[0]["price_on_request"] is False and asked[0]["price_on_request"] is True


def test_on_request_is_not_called_last_seasons_price() -> None:
    cards = [{"last_season": True, "price_label": ON_REQUEST, "weekly_price": None}]
    assert search_note(cards, None) is None


def test_trust_summary_does_not_call_an_on_request_price_missing() -> None:
    from campfinder.services.camps import build_trust_summary
    asked = build_trust_summary({"price_on_request": True}, [], False)
    plain = build_trust_summary({}, [], False)
    assert "price_min" not in asked.fields_missing and "price_per_week" not in asked.fields_missing
    assert "price_min" in plain.fields_missing

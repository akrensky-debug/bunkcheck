"""The home page's first look: a town and ages in, eight weeks of real camps out."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

import pytest

from campfinder.services.first_look import summer_mondays

MONDAYS = summer_mondays(2027)


def _camp(db, name: str, weeks: list[date], *, days: int = 5, **over) -> str:
    cid = str(uuid.uuid4())
    db.table("camps").insert({"id": cid, "name": name, "slug": name.lower(), "city": "Providence", "state": "RI",
                              "camp_type": "day", "is_active": True, "age_min": 5, "age_max": 12,
                              "price_per_week": 300, "last_updated_date": "2026-11-20T00:00:00+00:00", **over}).execute()
    for m in weeks:
        db.table("sessions").insert({"camp_id": cid, "start_date": m.isoformat(),
                                     "end_date": (m + timedelta(days=days - 1)).isoformat(), "price": None}).execute()
    return cid


def _look(client, **body) -> dict:
    res = client.post("/api/v1/summer/first-look", json={"location": "Providence", **body})
    assert res.status_code == 200, res.text
    return res.json()


def _names(look: dict, kid: int = 0) -> list[str | None]:
    return [w["kids"][kid]["camp"] and w["kids"][kid]["camp"]["name"] for w in look["weeks"]]


def test_eight_mondays_from_late_june() -> None:
    assert MONDAYS[0] == date(2027, 6, 28) and MONDAYS[-1] == date(2027, 8, 16)
    assert summer_mondays(2030)[0] == date(2030, 6, 24)  # the 24th is itself a Monday


def test_camps_fill_the_weeks_they_run_and_the_rest_stay_open(db, client) -> None:
    _camp(db, "Arts", MONDAYS[:3])
    look = _look(client)
    assert look["location"] == "Providence, RI" and look["season"] == 2027 and look["camps_nearby"] == 1
    assert _names(look) == ["Arts"] * 3 + [None] * 5
    first = look["weeks"][0]["kids"][0]
    assert first["camp"]["price"] == 300 and first["camp"]["price_label"] == "$300/week" and first["others"] == 0
    assert look["updated_from"] == look["updated_to"] == "2026-11-20"


def test_each_kid_gets_a_camp_that_takes_their_age_and_one_camp_when_it_takes_both(db, client) -> None:
    _camp(db, "Little", MONDAYS, age_max=7)
    _camp(db, "Big", MONDAYS, age_min=8)
    look = _look(client, ages=[9, 6])
    assert set(_names(look, 0)) == {"Big"} and set(_names(look, 1)) == {"Little"}
    _camp(db, "Both", MONDAYS[:1], description_short="x")
    db.tables["camps"] = [c for c in db.tables["camps"] if c["name"] != "Big"]
    look = _look(client, ages=[9, 6])
    assert (_names(look, 0)[0], _names(look, 1)[0]) == ("Both", "Both")


def test_good_camps_take_turns(db, client) -> None:
    for n in range(4):
        _camp(db, f"Camp{n}", MONDAYS)
    # Camps that rank higher but don't run in these weeks don't get in the way of taking turns.
    names = _names(_look(client))
    assert None not in names and len(set(names)) == 4 and max(names.count(n) for n in names) <= 3


def test_a_posted_price_goes_first_and_an_unpriced_camp_still_fills_the_week(db, client) -> None:
    _camp(db, "Unpriced", MONDAYS, price_per_week=None, description_short="Fuller listing", aca_accredited=True)
    _camp(db, "Priced", MONDAYS[:4])
    assert _names(_look(client)) == ["Priced"] * 4 + ["Unpriced"] * 4


def test_an_open_week_says_how_many_ran_last_year(db, client) -> None:
    _camp(db, "Old", [m - timedelta(weeks=52) for m in MONDAYS])
    # This one posted 2027 and dropped the first week, so its dates aren't "still to come".
    _camp(db, "Moved", [m - timedelta(weeks=52) for m in MONDAYS] + MONDAYS[1:])
    cell = _look(client)["weeks"][0]["kids"][0]
    assert cell["camp"] is None and cell["ran_last_year"] == 1


def test_a_camp_without_a_weekly_price_says_so(db, client) -> None:
    _camp(db, "Quiet", MONDAYS, price_per_week=None, price_on_request=True)
    camp = _look(client)["weeks"][0]["kids"][0]["camp"]
    assert camp["price"] is None and camp["price_label"] == "Rates on request"


@pytest.mark.parametrize("over", [{"camp_type": "sleepaway"}, {"is_active": False}, {"days": 12}, {"days": 2}])
def test_only_one_week_day_camps_we_list(db, client, over) -> None:
    _camp(db, "No", MONDAYS, **over)
    assert set(_names(_look(client))) == {None}


def test_a_town_we_dont_know_says_so(db, client) -> None:
    look = _look(client, location="Atlantis")
    assert look["location_found"] is False and look["weeks"] == []


@pytest.mark.parametrize("body", [{"location": ""}, {"ages": [1]}, {"ages": [5] * 5}, {"location": "x" * 81}, {"name": "Maya"}])
def test_refuses_what_it_doesnt_need(client, body) -> None:
    assert client.post("/api/v1/summer/first-look", json={"location": "Providence", **body}).status_code == 422

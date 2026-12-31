"""Towns as people type them. Found 1 December 2026: "south kingstown, rhode island" found nothing."""

from __future__ import annotations

import pytest

from campfinder.services.geo import nearest_place
from campfinder.seed.cities import resolve_location, suggest_places


@pytest.mark.parametrize("typed", [
    "south kingstown, rhode island", "South Kingstown, RI", "South Kingstown RI", "South Kingstown",
    "south kingstown rhode island", "South Kingstown, RI 02879", "  South   Kingstown ,  R.I. ",
])
def test_every_way_of_writing_a_town_finds_it(typed: str) -> None:
    assert resolve_location(typed)[0] == "South Kingstown, RI"


def test_a_name_several_states_share_means_ours_unless_the_state_says_otherwise() -> None:
    assert resolve_location("Warwick")[0] == "Warwick, RI"
    assert resolve_location("Warwick, NY")[0] == "Warwick, NY"
    assert resolve_location("Warwick New York")[0] == "Warwick, NY"


@pytest.mark.parametrize("typed", ["Nowhere, RI", "Providence, XX", "02879", "", ","])
def test_what_we_dont_know_is_none(typed: str) -> None:
    assert resolve_location(typed) is None


def test_suggestions_start_with_what_was_typed_ours_first() -> None:
    assert suggest_places("south k") == ["South Kingstown, RI"]
    assert suggest_places("war")[:2] == ["Warren, RI", "Warwick, RI"]
    assert "North Kingstown, RI" in suggest_places("kings")  # a later word counts too
    assert suggest_places("p") == []  # one letter is too few


def test_api_search_says_which_town_it_used_or_that_it_doesnt_know(client) -> None:
    r = client.post("/api/v1/search", json={"location": "south kingstown, rhode island"}).json()
    assert r["location"] == "South Kingstown, RI" and r["location_found"] is True
    r = client.post("/api/v1/search", json={"location": "Atlantis"}).json()
    assert r["location"] == "Atlantis" and r["location_found"] is False and r["results"] == []
    assert client.get("/api/v1/places", params={"q": "south k"}).json() == ["South Kingstown, RI"]


@pytest.mark.parametrize("typed, label", [
    ("Chicago", "Chicago, IL"), ("chicago, illinois", "Chicago, IL"), ("Naperville IL", "Naperville, IL"),
    ("St. Charles, IL", "St. Charles, IL"), ("Oak Park, IL 60302", "Oak Park, IL"),
    ("New York, NY", "New York, NY"), ("nyc", "New York, NY"), ("New York City", "New York, NY"),
    ("New York City, NY", "New York, NY"), ("Brooklyn", "Brooklyn, NY"),
])
def test_chicago_area_and_new_york_city_towns(typed: str, label: str) -> None:
    found = resolve_location(typed)
    assert found and found[0] == label


def test_a_name_illinois_shares_still_means_our_town_first() -> None:
    assert resolve_location("Barrington")[0] == "Barrington, RI"
    assert resolve_location("Barrington, IL")[0] == "Barrington, IL"
    assert nearest_place(41.88, -87.63) == "Chicago, IL"

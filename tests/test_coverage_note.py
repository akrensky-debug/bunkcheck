"""What the assistant says when a search comes back empty: outside our states, or just no match."""

from __future__ import annotations

from campfinder import mcp_server
from campfinder.agent import runner, tools
from campfinder.routers import activity
from campfinder.seed.import_real import load_dataset

STATES = "CT, MA, ME, NH, NJ, NY, PA, RI, VT"


def test_only_states_with_camps_count_as_covered() -> None:
    assert tools.COVERED_STATES == {"CT", "IL", "MA", "ME", "NH", "NJ", "NY", "PA", "RI", "VT"}
    listed = {c["state"] for _, c in load_dataset()}
    assert listed == tools.COVERED_STATES                 # a new state in data/camps has to be added here


def test_an_empty_search_outside_those_states_says_so() -> None:
    for place in ("Columbus, OH", "Milwaukee, WI", "Miami, FL"):
        note = tools._empty_note(place, "No camps matched.")
        assert place in note and STATES in note and "Chicago" in note


def test_an_empty_search_inside_them_keeps_the_ordinary_note() -> None:
    assert tools._empty_note("Providence, RI", "No camps matched.") == "No camps matched."
    assert tools._empty_note("Naperville, IL", "No camps matched.") == "No camps matched."
    assert tools._empty_note("Providence", "No camps matched.") == "No camps matched."  # no state given


def test_every_place_that_states_coverage_agrees() -> None:
    texts = [tools.LOCATION_HELP, tools.OUTSIDE_COVERAGE, mcp_server.INSTRUCTIONS, activity.NEAR_HELP, runner.SYSTEM_PROMPT]
    for text in texts:
        assert STATES in " ".join(text.split()) and "Chicago" in text

"""The price recheck flags a page that moved on, and reads prices however a page prints them."""

from campfinder.ingest.recheck import amounts, flags_for


def test_amounts_reads_every_way_a_price_is_printed() -> None:
    text = "Tuition $1,800 per session. Half day 575.00. Weekly: $\n375\n.00. Call 401-555-1212."
    seen = amounts(text)
    assert {1800, 575, 375} <= seen


def test_flags() -> None:
    job = {"season": 2026, "prices": [450, 900]}
    assert flags_for(job, "Summer 2027 registration opens soon. $450 a week, $900 two weeks", 2027)["flags"] == ["now_next"]
    out = flags_for(job, "2026 camp: $475 a week, $900 two weeks", 2027)
    assert out["flags"] == ["price_missing"] and out["missing"] == [450]
    assert flags_for({"season": 2027, "prices": [450]}, "2027 camp $450", 2027)["flags"] == []

"""The public registration calendar: checked dates only, one row per camp, and its feed."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi.testclient import TestClient

from campfinder.booking.service import local_tz
from campfinder.services import registration_calendar as cal

WHEELER, PCD, PARK, CLOSED, FULLER = (f"0000000{n}-0000-0000-0000-000000000000" for n in range(1, 6))
NOTE = 'From the camp\'s site, checked 2026-11-13: "Registration opens"; date is for new families; day only'


def _in(days: float, hour_utc: int | None = None) -> str:
    t = datetime.now(timezone.utc) + timedelta(days=days)
    if hour_utc is not None:
        t = t.replace(hour=hour_utc, minute=0, second=0, microsecond=0)
    return t.isoformat()


def _day(days: int) -> str:
    """Local midnight: how a day given without a time is stored."""
    local = datetime.now(local_tz()) + timedelta(days=days)
    return local.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()


def _utc(ts: str) -> str:
    """As Postgres returns it; the in-memory fake compares timestamps as text."""
    return datetime.fromisoformat(ts).astimezone(timezone.utc).isoformat()


def _seed(db: Any) -> None:
    db.table("camps").insert([
        {"id": WHEELER, "slug": "wheeler", "name": "Wheeler Summer Camp", "city": "Seekonk", "state": "MA", "is_active": True},
        {"id": PCD, "slug": "pcd", "name": "Summer at PCD", "city": "East Providence", "state": "RI", "is_active": True},
        {"id": PARK, "slug": "park", "name": "Summer at Park", "city": "Brookline", "state": "MA", "is_active": True},
        {"id": CLOSED, "slug": "closed", "name": "Closed Camp", "city": "Boston", "state": "MA", "is_active": False},
        {"id": FULLER, "slug": "fuller", "name": "Camp Fuller", "city": "Wakefield", "state": "RI", "is_active": True},
    ]).execute()
    db.table("registration_windows").insert([
        {"camp_id": PARK, "opens_at": _in(20, hour_utc=17), "verified": True, "source_url": "https://park.example.org",
         "notes": NOTE},
        {"camp_id": WHEELER, "opens_at": _in(-3), "verified": True, "notes": "date is for returning families"},
        {"camp_id": WHEELER, "opens_at": _day(9), "verified": True, "notes": "date is for everyone"},
        {"camp_id": PCD, "opens_at": _in(5), "verified": False},           # found, not checked by a person yet
        {"camp_id": CLOSED, "opens_at": _in(2), "verified": True},         # the camp is not published
        {"camp_id": FULLER, "opens_at": _in(-5), "verified": True},        # opened recently, nothing ahead
        {"camp_id": FULLER, "opens_at": _in(-60), "verified": True},       # too long ago to show
    ]).execute()


def test_one_row_per_camp_next_opening_first_then_recently_opened(client: TestClient, db: Any) -> None:
    _seed(db)
    rows = client.get("/api/v1/registration/calendar").json()["openings"]
    assert [(r["name"], r["status"]) for r in rows] == [
        ("Camp Fuller", "open"), ("Wheeler Summer Camp", "upcoming"), ("Summer at Park", "upcoming")]
    park = rows[-1]
    assert park["source_url"] == "https://park.example.org"
    assert park["checked_on"] == "2026-11-13" and park["opens_for"] == "new families"
    assert park["has_time"] is True
    assert rows[1]["opens_for"] is None and rows[1]["has_time"] is False   # "everyone" says nothing extra


def test_nothing_checked_is_empty(client: TestClient, db: Any) -> None:
    assert client.get("/api/v1/registration/calendar").json()["openings"] == []
    feed = client.get("/api/v1/registration/calendar.ics")
    assert feed.status_code == 200 and "BEGIN:VCALENDAR" in feed.text and "BEGIN:VEVENT" not in feed.text


def test_feed_has_upcoming_only_timed_and_all_day(client: TestClient, db: Any) -> None:
    _seed(db)
    feed = client.get("/api/v1/registration/calendar.ics")
    assert feed.headers["content-type"].startswith("text/calendar")
    text = feed.text.replace("\r\n ", "")
    assert text.count("BEGIN:VEVENT") == 2                 # Fuller already opened
    assert "SUMMARY:Registration opens: Summer at Park" in text
    assert "/camps/park" in text and "park.example.org" in text
    park = text.split("SUMMARY:Registration opens: Summer at Park")[0].rsplit("BEGIN:VEVENT", 1)[1]
    assert "DTSTART:" in park and "T170000Z" in park       # a timed opening keeps its time
    assert "DTSTART;VALUE=DATE:" in text                   # a day-only opening is all day


def test_parsers() -> None:
    assert cal.checked_on(NOTE) == "2026-11-13" and cal.checked_on(None) is None
    # Read on 13 November, then checked by a person on 3 December: show the later day.
    pcd = ("From the camp's site, checked 2026-11-13: \"Registration for summer 2027 will open on "
           "December 1, 2026.\"; day only, no time given; Open as of 3 December 2026. Checked by "
           "Andrew Krensky; verified by Andrew Krensky on 2026-12-03")
    assert cal.checked_on(pcd) == "2026-12-03"
    assert cal.opens_for(NOTE) == "new families"
    assert cal.opens_for("date is for everyone (first come, first served)") is None
    assert cal.opens_for("date is for lottery entries; day only") == "lottery entries"


def test_not_posted_lists_live_region_camps_without_a_checked_date(client: TestClient, db: Any) -> None:
    _seed(db)
    for cid, region in ((WHEELER, "Providence, RI"), (PCD, "Providence, RI"), (FULLER, "Providence, RI"),
                        (PARK, "Boston, MA"), (CLOSED, "Providence, RI")):
        db.table("camps").update({"region": region}).eq("id", cid).execute()
    body = client.get("/api/v1/registration/calendar").json()
    # Wheeler and Fuller have checked dates this season; PCD's isn't checked; Closed is unpublished.
    assert body["region"] == "Providence, RI"
    assert [c["name"] for c in body["not_posted"]] == ["Summer at PCD"]
    boston = client.get("/api/v1/registration/calendar", params={"region": "Boston, MA"}).json()["not_posted"]
    assert boston == []   # Park has a checked date


def test_a_day_only_opening_stays_upcoming_and_in_the_feed_all_day(client: TestClient, db: Any) -> None:
    db.table("camps").insert([
        {"id": PARK, "slug": "park", "name": "Today Camp", "city": "Brookline", "state": "MA", "is_active": True},
        {"id": PCD, "slug": "pcd", "name": "Yesterday Camp", "city": "Boston", "state": "MA", "is_active": True},
    ]).execute()
    db.table("registration_windows").insert([
        {"camp_id": PARK, "opens_at": _utc(_day(0)), "verified": True},
        {"camp_id": PCD, "opens_at": _utc(_day(-1)), "verified": True},
    ]).execute()
    rows = client.get("/api/v1/registration/calendar").json()["openings"]
    assert {r["name"]: r["status"] for r in rows} == {"Today Camp": "upcoming", "Yesterday Camp": "open"}
    feed = client.get("/api/v1/registration/calendar.ics").text
    assert "Today Camp" in feed and "Yesterday Camp" not in feed
    home = client.get("/api/v1/registration/upcoming").json()["openings"]
    assert [o["name"] for o in home] == ["Today Camp"]

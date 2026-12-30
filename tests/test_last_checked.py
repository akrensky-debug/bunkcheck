"""'Last checked Dec 8, 11:08 a.m.' and the page we read: when a registration date counts as checked."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi.testclient import TestClient

from campfinder.services import last_checked

TENACRE, PARK, MOVED, FAILED = (f"0000000{n}-0000-0000-0000-00000000000a" for n in range(1, 5))
PAGE = "https://www.tenacrecds.org/summer-programs"
REREAD = "2026-12-08T16:08:14+00:00"  # 11:08 a.m. Eastern


def _in(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def _seed(db: Any) -> None:
    db.table("camps").insert([
        {"id": cid, "slug": slug, "name": name, "city": "Providence", "state": "RI", "is_active": True}
        for cid, slug, name in ((TENACRE, "tenacre", "Tenacre Day Camp"), (PARK, "park", "Summer at Park"),
                                (MOVED, "moved", "Moved Camp"), (FAILED, "failed", "Failed Camp"))
    ]).execute()
    db.table("registration_windows").insert([
        {"camp_id": TENACRE, "opens_at": _in(10), "verified": True, "source_url": PAGE,
         "notes": "From the camp's site, checked 2026-11-13: \"...\""},
        {"camp_id": PARK, "opens_at": _in(11), "verified": True, "source_url": "https://park.example.org/dates",
         "notes": "From the camp's site, checked 2026-11-13; verified by Andrew Krensky on 2026-12-03"},
        {"camp_id": MOVED, "opens_at": _in(12), "verified": True, "source_url": "https://moved.example.org",
         "notes": "From the camp's site, checked 2026-11-20"},
        {"camp_id": FAILED, "opens_at": _in(13), "verified": True, "source_url": "https://failed.example.org",
         "notes": "From the camp's site, checked 2026-11-21"},
    ]).execute()
    db.table("registration_watch_pages").insert([
        # Read unchanged (trailing slash and "www." don't make it another page): counts, with its time.
        {"camp_id": TENACRE, "url": "https://tenacrecds.org/summer-programs/", "last_checked_at": REREAD, "last_status": "unchanged"},
        # A different page of the camp doesn't vouch for this date.
        {"camp_id": PARK, "url": "https://park.example.org/", "last_checked_at": REREAD, "last_status": "unchanged"},
        # Unchanged, but the job found a different date that waits for a person: not a check.
        {"camp_id": MOVED, "url": "https://moved.example.org", "last_checked_at": REREAD, "last_status": "unchanged"},
        # The read failed: we didn't see the date, so it doesn't count.
        {"camp_id": FAILED, "url": "https://failed.example.org", "last_checked_at": REREAD, "last_status": "failed"},
    ]).execute()
    db.table("registration_findings").insert([
        {"camp_id": MOVED, "url": "https://moved.example.org", "season_year": 2027, "opens_on": "2027-02-01",
         "quote": "Registration opens February 1", "status": "new"},
    ]).execute()


def test_the_later_of_a_reread_and_a_person_counts_and_failures_never_do(client: TestClient, db: Any) -> None:
    _seed(db)
    got = {o["name"]: o["last_checked"] for o in client.get("/api/v1/registration/upcoming").json()["openings"]}
    assert got["Tenacre Day Camp"] == {"at": REREAD, "has_time": True, "url": PAGE}
    assert got["Summer at Park"] == {"at": "2026-12-03", "has_time": False, "url": "https://park.example.org/dates"}
    assert got["Moved Camp"] == {"at": "2026-11-20", "has_time": False, "url": "https://moved.example.org"}
    assert got["Failed Camp"] == {"at": "2026-11-21", "has_time": False, "url": "https://failed.example.org"}


def test_the_camp_page_and_the_calendar_say_the_same(client: TestClient, db: Any) -> None:
    _seed(db)
    camp = client.get(f"/api/v1/camps/{TENACRE}/registration").json()
    assert camp["last_checked"] == {"at": REREAD, "has_time": True, "url": PAGE}
    calendar = client.get("/api/v1/registration/calendar").json()["openings"]
    assert next(o for o in calendar if o["name"] == "Tenacre Day Camp")["last_checked"]["at"] == REREAD


def test_a_date_with_no_check_on_record_has_none() -> None:
    assert last_checked.checked_on("From the owner by email") is None
    assert last_checked.checked_on("checked 2026-11-13; verified by A on 2026-12-03") == "2026-12-03"

"""The Monday and Tuesday re-read: found dates go to a person, then to parents who hearted the camp."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, time, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from campfinder.booking.service import local_tz
from campfinder.ingest.fetch import Refused, Source
from campfinder.watch import read, service
from tests.booking.conftest import CAMP, OTHER_CAMP
from tests.booking.test_hearts import first_heart
from tests.booking.test_alerts import run as run_alerts
from tests.fakes import FakeSupabase

PAGE = ("Summer 2027 at Riverside. Our weeks run June 28 to August 20. "
        "Registration for summer 2027 opens Tuesday, January 12, 2027 at 9:00 AM for new families. "
        "Returning families may register on January 5.")
QUOTE = "Registration for summer 2027 opens Tuesday, January 12, 2027 at 9:00 AM for new families."


def monday(hour: int = 6, weeks: int = 0) -> datetime:
    d = date(2026, 12, 7) + timedelta(weeks=weeks)          # a Monday
    return datetime.combine(d, time(hour), tzinfo=local_tz())


@pytest.fixture
def camps(db: FakeSupabase, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WATCH_REGIONS", "Providence, RI")
    monkeypatch.setenv("OWNER_FORWARD_TO", "andrew@example.com")
    for c in db.tables["camps"]:
        c.update({"region": "Providence, RI", "is_active": True, "website_url": f"https://{c['id'][:4]}.example/"})


class Web:
    """Pages by URL; a URL mapped to an exception raises it."""

    def __init__(self, pages: dict[str, Any]) -> None:
        self.pages, self.fetched = pages, []

    async def __call__(self, url: str) -> Source:
        self.fetched.append(url)
        page = self.pages.get(url, "Nothing about registration here.")
        if isinstance(page, Exception):
            raise page
        return Source(url=url, kind="html", title=None, text=page)


def reader(answer: dict[str, Any] | None):
    """Stands in for Claude: returns a canned answer, checked by the real read.check."""
    calls: list[str] = []

    async def read_page(camp_name: str, url: str, text: str, season: int, today: date) -> read.Found | None:
        calls.append(url)
        if answer is None or not read.snippets(text):
            return None
        return read.check(read.Opening(**answer), text, season)
    read_page.calls = calls  # type: ignore[attr-defined]
    return read_page


GOOD = {"found": True, "season_year": 2027, "opens_on": "2027-01-12", "opens_time": "09:00",
        "opens_for": "new families", "quote": QUOTE}


def go(now: datetime, web: Web, answer: dict[str, Any] | None = GOOD, **kw: Any) -> dict[str, Any]:
    return asyncio.run(service.run(now, fetcher=web, reader=reader(answer), **kw))


def test_check_keeps_only_quoted_dates_for_the_season() -> None:
    assert read.check(read.Opening(**GOOD), PAGE, 2027).opens_time == "09:00"
    assert read.check(read.Opening(**{**GOOD, "quote": "Registration opens January 12."}), PAGE, 2027) is None
    assert read.check(read.Opening(**{**GOOD, "season_year": 2026}), PAGE, 2027) is None
    assert read.check(read.Opening(**{**GOOD, "opens_on": "2026-03-01"}), PAGE, 2027) is None
    assert read.check(read.Opening(found=False), PAGE, 2027) is None
    assert read.check(read.Opening(**{**GOOD, "opens_for": "everyone"}), PAGE, 2027).opens_for is None
    assert "January 12" in read.snippets(PAGE) and read.snippets("Our camp is fun. Call us.") == ""


def test_runs_only_monday_and_tuesday_mornings(client: TestClient, db: FakeSupabase, camps: None) -> None:
    web = Web({})
    assert go(monday(6) - timedelta(days=1), web) == {"ran": False}          # Sunday
    assert go(monday(13), web) == {"ran": False}                             # Monday afternoon
    assert go(monday(6) + timedelta(days=2), web) == {"ran": False}          # Wednesday
    assert go(monday(6) + timedelta(days=1), web)["ran"] is True             # Tuesday morning


def test_found_date_reaches_a_person_then_hearted_parents(client: TestClient, db: FakeSupabase, outbox: list,
                                                          camps: None) -> None:
    key = first_heart(client, outbox)                     # a parent hearts Riverside (CAMP)
    web = Web({f"https://{CAMP[:4]}.example/": PAGE, "https://riverside.example/register": "Sign up soon!"})
    out = go(monday(6), web)
    assert out["read"] == 2 and out["left_today"] == 0 and out["digest_findings"] == 1
    digest = outbox[-1]
    assert digest.to == "andrew@example.com" and "Riverside Soccer Camp" in digest.text and QUOTE in digest.text
    token = next(w for w in digest.text.split() if "/dates/review/" in w).rsplit("/", 1)[1]

    # Nothing reaches the parent until a person puts it on the calendar.
    assert run_alerts(monday(9))["addresses_emailed"] == 0
    view = client.get(f"/api/v1/registration-findings/{token}").json()
    assert view["status"] == "emailed" and view["quote"] == QUOTE and view["calendar_now"] is None
    done = client.post(f"/api/v1/registration-findings/{token}/apply", json={"by": "Andrew Krensky"}).json()
    assert done["status"] == "applied" and done["handled_by"] == "Andrew Krensky"
    w = db.tables["registration_windows"][0]
    assert w["verified"] and w["camp_id"] == CAMP and "verified by Andrew Krensky" in w["notes"]
    assert datetime.fromisoformat(w["opens_at"]).astimezone(local_tz()) == datetime(2027, 1, 12, 9, tzinfo=local_tz())

    sent = run_alerts(monday(9))
    assert sent["addresses_emailed"] == 1 and outbox[-1].to == "mom@example.com"
    assert client.get("/api/v1/hearts", headers={"X-Heart-Key": key}).json()["camps"][0]["opens_at"]


def test_second_day_skips_unchanged_pages_and_known_dates(client: TestClient, db: FakeSupabase, outbox: list,
                                                         camps: None) -> None:
    web = Web({f"https://{CAMP[:4]}.example/": PAGE})
    go(monday(6), web)
    first = len(outbox)
    tuesday = monday(6) + timedelta(days=1)
    r = reader(GOOD)
    out = asyncio.run(service.run(tuesday, fetcher=web, reader=r))
    assert out["read"] == 2 and r.calls == []             # same text: Claude isn't asked again
    assert len(outbox) == first and len(db.tables["registration_findings"]) == 1


def test_a_date_already_on_the_calendar_is_not_news(client: TestClient, db: FakeSupabase, outbox: list,
                                                    camps: None) -> None:
    db.table("registration_windows").insert({"camp_id": CAMP, "verified": True,
        "opens_at": datetime(2027, 1, 12, 9, tzinfo=local_tz()).isoformat()}).execute()
    out = go(monday(6), Web({f"https://{CAMP[:4]}.example/": PAGE}))
    assert out["digest_findings"] == 0 and db.tables.get("registration_findings", []) == []


def test_refusal_is_final_and_recorded(client: TestClient, db: FakeSupabase, outbox: list, camps: None) -> None:
    web = Web({f"https://{CAMP[:4]}.example/": Refused("riverside refused an automated request (403)")})
    out = go(monday(6), web)
    pages = {p["url"]: p for p in db.tables["registration_watch_pages"]}
    assert pages[f"https://{CAMP[:4]}.example/"]["last_status"] == "refused"
    assert web.fetched.count(f"https://{CAMP[:4]}.example/") == 1           # asked once, not retried
    assert out["digest_findings"] == 0


def test_slices_spread_the_pass_over_the_morning(client: TestClient, db: FakeSupabase, outbox: list,
                                                camps: None) -> None:
    web = Web({f"https://{CAMP[:4]}.example/": PAGE})
    first = go(monday(5), web, limit=1)
    assert first["read"] == 1 and first["left_today"] == 1 and first["digest_findings"] == 0
    second = go(monday(6), web, limit=1)
    assert second["read"] == 1 and second["left_today"] == 0
    assert go(monday(7), web, limit=1)["read"] == 0        # nothing left today


def test_wrong_date_leaves_the_calendar_alone(client: TestClient, db: FakeSupabase, outbox: list,
                                              camps: None) -> None:
    go(monday(6), Web({f"https://{CAMP[:4]}.example/": PAGE}))
    token = next(w for w in outbox[-1].text.split() if "/dates/review/" in w).rsplit("/", 1)[1]
    out = client.post(f"/api/v1/registration-findings/{token}/reject", json={"by": "Andrew"}).json()
    assert out["status"] == "rejected" and not db.tables.get("registration_windows")
    assert client.get("/api/v1/registration-findings/not-a-token").status_code == 404


def test_a_day_printed_with_another_year_is_rejected() -> None:
    # Mass Audubon, 7 December: the page still said 2026 for a 2027 date.
    stale = "Online registration opens January 14, 2026, at 6:00 am."
    page = f"2027 Camp Registration Details. {stale}"
    answer = {"found": True, "season_year": 2027, "opens_on": "2027-01-14", "opens_time": "06:00", "quote": stale}
    assert read.year_disagrees(stale, date(2027, 1, 14))
    assert read.check(read.Opening(**answer), page, 2027) is None
    # A year elsewhere in the sentence is fine: the day itself carries none.
    ok = "Registration for Summer 2027 will open on December 7th."
    assert not read.year_disagrees(ok, date(2026, 12, 7))
    assert read.check(read.Opening(found=True, season_year=2027, opens_on="2026-12-07", quote=ok), ok, 2027)
    assert not read.year_disagrees("Opens 1/13/2027 at 9am", date(2027, 1, 13))
    assert read.year_disagrees("Opens 1/13/2026 at 9am", date(2027, 1, 13))


def test_findings_already_on_the_calendar_close_and_skip_the_email(client: TestClient, db: FakeSupabase,
                                                                  outbox: list, camps: None) -> None:
    go(monday(6), Web({f"https://{CAMP[:4]}.example/": PAGE}))
    assert db.tables["registration_findings"][0]["status"] == "emailed"
    sent = len(outbox)
    # Another session checks the same date into the calendar.
    db.table("registration_windows").insert({"camp_id": CAMP, "verified": True,
        "opens_at": datetime(2027, 1, 12, 9, tzinfo=local_tz()).isoformat()}).execute()
    out = go(monday(6, weeks=1), Web({f"https://{CAMP[:4]}.example/": PAGE + " "}))
    f = db.tables["registration_findings"][0]
    assert out["closed_already_on_calendar"] == 1 and f["status"] == "applied" and f["handled_by"] == service.SETTLED_BY
    assert len(db.tables["registration_findings"]) == 1 and len(outbox) == sent   # nothing new to email


def test_registration_portals_are_skipped_for_the_camps_own_site() -> None:
    assert service.is_portal("https://gordonschool.campbrainregistration.com/")
    assert service.is_portal("https://programregistration.veracross.com/App/rockyhill/x")
    assert service.is_portal("https://oldcolonyymca.my.site.com/s/")
    assert not service.is_portal("https://www.rockyhill.org/summer/")
    assert not service.is_portal("https://www.ultracamp.com/info/upcomingsessions.aspx")   # it prints dates
    camp = {"registration_url": "https://x.campintouch.com/ui/forms", "website_url": "https://camp.example/summer"}
    assert service._urls(camp, []) == ["https://camp.example/summer"]


def test_a_broken_listing_link_is_in_mondays_email(client: TestClient, db: FakeSupabase, outbox: list,
                                                   camps: None) -> None:
    from campfinder.ingest.fetch import FetchError
    gone = f"https://{CAMP[:4]}.example/"
    web = Web({gone: FetchError(f"{gone} returned 404")})
    out = go(monday(6), web)
    assert out["digest_findings"] == 0
    email = outbox[-1]
    assert email.subject == "Listing links to fix: 1" and "Riverside Soccer Camp: " + gone in email.text
    sent = len(outbox)
    for hour in (7, 8, 9, 10, 11):                    # the rest of Monday's ticks: no repeats
        go(monday(hour), web)
    assert len(outbox) == sent
    go(monday(6) + timedelta(days=1), web)            # Tuesday: no findings, so no second reminder
    assert len(outbox) == sent


def test_broken_links_ride_along_with_findings(client: TestClient, db: FakeSupabase, outbox: list,
                                               camps: None) -> None:
    from campfinder.ingest.fetch import FetchError
    db.tables["camps"][1]["website_url"] = "https://gone.example/"
    web = Web({f"https://{CAMP[:4]}.example/": PAGE, "https://gone.example/": FetchError("https://gone.example/ returned 404")})
    go(monday(6) + timedelta(days=1), web)            # a Tuesday with a finding
    email = outbox[-1]
    assert email.subject.startswith("Registration dates to check") and "https://gone.example/" in email.text

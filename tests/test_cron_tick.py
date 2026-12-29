"""The hourly tick runs each scheduled job at the right local hour, behind the cron secret."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from campfinder.jobs import tick as tick_mod

NY = ZoneInfo("America/New_York")


@pytest.fixture
def calls(monkeypatch):
    seen: list[tuple[str, object]] = []

    async def alerts_run(now, dry_run=False):
        seen.append(("alerts", dry_run))
        return {"addresses_emailed": 0, "emails": []}

    async def registration_run(today, dry_run=False):
        seen.append(("registration", today))
        return {"families_emailed": 0, "emails": []}

    async def household(today, *, weekly=None, dry_run=False, slot=None):
        seen.append((f"household_{slot}", today))
        return []

    async def inquiries(now, dry_run=False):
        seen.append(("inquiries", dry_run))
        return {}

    async def watch_run(now, dry_run=False):
        seen.append(("watch", dry_run))
        return {"ran": True}

    async def guests(now, dry_run=False):
        seen.append(("guests", dry_run))
        return {}

    monkeypatch.setattr(tick_mod.guest_cleanup, "run", guests)
    monkeypatch.setattr(tick_mod.alerts, "run", alerts_run)
    monkeypatch.setattr(tick_mod.watch, "run", watch_run)
    monkeypatch.setattr(tick_mod, "inquiry_jobs", inquiries)
    monkeypatch.setattr(tick_mod.registration_reminders, "run", registration_run)
    monkeypatch.setattr(tick_mod, "household_reminders", household)
    return seen


@pytest.mark.parametrize("hour,expected", [
    (3, ["alerts", "inquiries", "guests"]),
    (7, ["alerts", "inquiries", "guests", "watch", "registration", "household_morning"]),   # a Tuesday
    (12, ["alerts", "inquiries", "guests"]),
    (18, ["alerts", "inquiries", "guests", "household_evening"]),
])
async def test_jobs_run_at_their_local_hour(calls, hour, expected) -> None:
    out = await tick_mod.tick(datetime(2027, 1, 12, hour, 5, tzinfo=NY))   # winter: UTC-5
    assert [c[0] for c in calls] == expected and out["local_hour"] == hour


async def test_summer_time_is_local_too(calls) -> None:
    await tick_mod.tick(datetime(2027, 7, 12, 11, 5, tzinfo=ZoneInfo("UTC")))   # 7:05am EDT
    assert "household_morning" in [c[0] for c in calls]


async def test_the_re_read_runs_monday_and_tuesday_mornings_only(calls) -> None:
    for day, hour, runs in ((11, 5, True), (11, 11, True), (11, 12, False), (12, 9, True), (13, 9, False),
                            (10, 9, False), (11, 4, False)):
        calls.clear()
        await tick_mod.tick(datetime(2027, 1, day, hour, 5, tzinfo=NY))   # 11 Jan 2027 is a Monday
        assert ("watch" in [c[0] for c in calls]) is runs, (day, hour)


def test_endpoint_needs_the_secret(client, calls, monkeypatch) -> None:
    url = "/api/v1/internal/cron/tick"
    assert client.post(url).status_code == 404
    monkeypatch.setenv("BOOKING_CRON_SECRET", "s3cret")
    assert client.post(url, headers={"X-Cron-Secret": "nope"}).status_code == 404
    res = client.post(url, params={"dry_run": True, "at": "2027-01-12T12:05:00+00:00"},
                      headers={"X-Cron-Secret": "s3cret"})
    assert res.status_code == 200 and res.json()["local_hour"] == 7 and res.json()["dry_run"] is True
    assert ("alerts", True) in calls


async def test_a_failed_cleanup_does_not_stop_the_reminders(calls, monkeypatch) -> None:
    async def broken(now, dry_run=False):
        raise RuntimeError("column does not exist")

    monkeypatch.setattr(tick_mod.guest_cleanup, "run", broken)
    out = await tick_mod.tick(datetime(2027, 1, 12, 7, 5, tzinfo=NY))
    assert out["guest_families"] == {"error": "RuntimeError"}
    assert [c[0] for c in calls] == ["alerts", "inquiries", "watch", "registration", "household_morning"]

"""Camps that take day and overnight campers: in both searches, and never an overnight session for a day gap."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import asyncpg
import pytest

from campfinder.agent import tools
from campfinder.seed import import_real
from campfinder.services.camp_types import is_day_session
from campfinder.services.coverage import check_coverage, week_options
from campfinder.services.first_look import _runs
from campfinder.services.search import search_camps, to_search_result

MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_day_and_overnight_camps.sql"))
IDS = {n: f"dddddddd-0000-0000-0000-00000000000{i}" for i, n in enumerate(["Day", "Jazz", "Music", "Woods", "Chess"], 1)}
TYPES = {"Day": ("day", False, False), "Jazz": ("specialty", False, True), "Music": ("sleepaway", True, True),
         "Woods": ("sleepaway", False, True), "Chess": ("specialty", False, False)}


@pytest.fixture
def camps(db: Any) -> Any:
    db.table("camps").insert([
        {"id": IDS[n], "name": n, "city": "Providence", "state": "RI", "zip": "02906", "is_active": True, "camp_type": kind,
         "is_day_camp": day or kind == "day", "is_sleepaway": night, "is_specialty": kind == "specialty"}
        for n, (kind, day, night) in TYPES.items()]).execute()
    return db


@pytest.mark.parametrize("filters, found", [
    ({"camp_type": "sleepaway"}, {"Jazz", "Music", "Woods"}),
    ({"camp_type": "day"}, {"Day", "Music"}),
    ({"camp_type": "specialty"}, {"Jazz", "Chess"}),
    ({"day_only": True}, {"Day", "Jazz", "Music", "Chess"}),
    ({}, set(TYPES)),
])
async def test_a_camp_with_both_shows_in_both_searches(camps: Any, filters: dict[str, Any], found: set[str]) -> None:
    rows = await search_camps(camps, location="Providence, RI", **filters)
    assert {r["name"] for r in rows} == found


async def test_the_assistant_is_told_a_camp_takes_both(camps: Any) -> None:
    out = await tools.run_tool("search_camps", {"location": "Providence, RI"})
    assert {c["name"] for c in out.content["camps"] if c.get("day_or_overnight")} == {"Jazz", "Music"}
    music = next(c for c in await search_camps(camps, location="Providence, RI") if c["name"] == "Music")
    assert to_search_result(music).is_day_camp and to_search_result(music).is_sleepaway


JAZZ = {"camp_type": "specialty", "is_sleepaway": True}
MUSIC = {"camp_type": "sleepaway", "is_sleepaway": True, "is_day_camp": True}


@pytest.mark.parametrize("camp, name, day", [
    (JAZZ, "Overnight", False), (JAZZ, "Commuter", True), (JAZZ, "Overnight or day", True), (JAZZ, "Shooting", True),
    (JAZZ, None, True), ({"camp_type": "specialty"}, "Sleepover Camp (overnight, Monday to Thursday)", False),
    (MUSIC, "Week 1 (commuter)", True), (MUSIC, "Week 1 (residential)", False), (MUSIC, "Mini-Camp Session 1", False),
    ({"camp_type": "sleepaway"}, "Day Camp Week 1", False),
])
def test_a_session_name_says_if_kids_go_home(camp: dict[str, Any], name: str | None, day: bool) -> None:
    assert is_day_session(camp, {"name": name}) is day


def test_open_weeks_get_the_day_session_not_the_overnight_one() -> None:
    week = {"start_date": "2027-07-05", "end_date": "2027-07-09"}
    for camp, night, day in ((JAZZ, "Overnight", "Commuter"), (MUSIC, "Week 1 (residential)", "Week 1 (commuter)")):
        row = {**camp, "id": IDS["Jazz"], "name": "Both", "city": "Providence", "sessions": [
            {"id": IDS["Day"], "name": night, "price": 1500, **week}, {"id": IDS["Chess"], "name": day, "price": 850, **week}]}
        assert [o.session_name for o in week_options([row], date(2027, 7, 5), None)] == [day]
        assert (_runs(row, date(2027, 7, 5)) or {})["name"] == day
        row["sessions"] = row["sessions"][:1]
        assert week_options([row], date(2027, 7, 5), None) == [] and _runs(row, date(2027, 7, 5)) is None


async def test_a_booked_commuter_week_still_checks_the_hours(camps: Any) -> None:
    """Overnight covers a long workday. The same camp's commuter session doesn't, until its hours are known."""
    fam, week = "dddddddd-9999-0000-0000-000000000001", {"start_date": "2027-07-05", "end_date": "2027-07-09"}
    camps.table("sessions").insert([
        {"id": f"dddddddd-0000-0000-0000-0000000000{i}{j}", "camp_id": IDS[c], "name": n, **week}
        for i, c, names in ((1, "Music", ("Residential", "Commuter")), (2, "Jazz", ("Overnight", "Commuter")))
        for j, n in enumerate(names)]).execute()
    camps.table("families").insert({"id": fam, "profile": {
        "kids": [{"name": "Maya", "age": 14}], "summer_start": "2027-07-05", "summer_end": "2027-07-09",
        "work_schedule": [{"parent": "Sam", "days": ["mon", "tue", "wed", "thu", "fri"],
                           "start": "08:00", "end": "18:00"}]}}).execute()
    for i, camp in ((1, "Music"), (2, "Jazz")):
        got = []
        for j in range(2):
            booked = {"title": camp, "child_name": "Maya", "camp_id": IDS[camp],
                      "session_id": f"dddddddd-0000-0000-0000-0000000000{i}{j}", **week}
            kid = (await check_coverage(fam, extra_events=[booked])).kids[0]
            got.append(kid.weeks[0].status)
        assert got[0] == "covered" and got[1] != "covered", (camp, got)


async def test_the_migration_matches_the_dataset_and_lands_once(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        sql = MIGRATION.read_text()
        records = [r for r in import_real.load_dataset(import_real.DATA_DIR) if import_real.camp_id(r[1]["slug"]) in sql]
        rows, *_ = built = import_real.build_rows(records)
        assert len(rows) == 22
        for statement in import_real.to_sql(*built):
            await migrated.execute(statement)
        ids = [r["id"] for r in rows]
        # Back to one flag each, with the three overnight camps typed specialty.
        await migrated.execute("UPDATE camps SET is_day_camp = camp_type = 'day', is_sleepaway = camp_type = 'sleepaway' "
                               "WHERE id = ANY($1::uuid[])", ids)
        night = [import_real.camp_id(s) for s in ("acadia-institute-of-oceanography-mount-desert", "smirkus-camp-greensboro",
                                                  "deer-lake-wilderness-school-killingworth")]
        await migrated.execute("UPDATE camps SET camp_type = 'specialty', is_sleepaway = FALSE, is_specialty = TRUE "
                               "WHERE id = ANY($1::uuid[])", night)
        confirmed = import_real.camp_id("newport-jazz-summer-camp-newport")
        await migrated.execute("UPDATE camps SET verification_status = 'camp_verified' WHERE id = $1", confirmed)
        await migrated.execute("DELETE FROM listing_changes WHERE camp_id = ANY($1::uuid[])", ids)
        for _ in range(2):
            await migrated.execute(sql)

        cols = ("camp_type", "is_day_camp", "is_sleepaway", "is_specialty")
        got = {r["id"]: tuple(r[c] for c in cols) for r in await migrated.fetch(
            "SELECT id::text, camp_type, is_day_camp, is_sleepaway, is_specialty FROM camps WHERE id = ANY($1::uuid[])", ids)}
        want = {r["id"]: tuple(r[c] for c in cols) for r in rows}
        want[confirmed] = ("specialty", False, False, True)
        assert got == want
        assert await migrated.fetchval("SELECT count(*) FROM listing_changes WHERE camp_id = ANY($1::uuid[])", ids) == 21
    finally:
        await tx.rollback()

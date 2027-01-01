"""At a camp with day and overnight places, a family sees, and budgets by, the price of the kind it asked for."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import asyncpg
import pytest

from campfinder.seed import import_real
from campfinder.services.camps import get_camp_detail
from campfinder.services.price import day_prices, overnight_prices, price_label, weekly_price
from campfinder.services.search import search_camps, to_search_result

MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_day_camp_prices.sql"))
W1, W2, BOTH = ("2027-07-18", "2027-07-24"), ("2027-07-25", "2027-08-01"), ("2027-07-18", "2027-08-01")
MUSIC = {"camp_type": "sleepaway", "is_sleepaway": True, "is_day_camp": True, "price_per_week": 1675, "price_min": 1050,
         "price_max": 3500, "price_per": "session"}


def s(name: str, price: float | None, dates: tuple[str, str] = W1) -> dict[str, Any]:
    return {"name": name, "price": price, "start_date": dates[0], "end_date": dates[1]}


MUSIC_SESSIONS = [s("Week 1 (residential)", 1675), s("Both weeks (commuter)", 2250, BOTH),
                  s("Week 1 (commuter)", 1050), s("Week 2 (commuter)", 1200, W2)]


@pytest.mark.parametrize("camp, sessions, label, weekly", [
    (MUSIC, MUSIC_SESSIONS, "$1,050 to $1,200/week", 1050),
    (MUSIC, [s("Day Camp Week 1", 483), s("Day Camp Week 2", 483, W2)], "$483/week", 483),
    # The listing quotes no week, so neither do we: a session price is not a weekly one.
    ({**MUSIC, "price_per_week": None}, [s("Overnight", 1500), s("Commuter", 850)], "$850 per session", None),
    # Only a two-week day session has a price.
    (MUSIC, [s("Both weeks (commuter)", 2250, BOTH)], "$2,250 per session", None),
])
def test_the_day_price_comes_from_the_day_sessions(
    camp: dict[str, Any], sessions: list[dict[str, Any]], label: str, weekly: float | None,
) -> None:
    by_day = {**camp, **(day_prices(camp, sessions) or {})}
    assert price_label(by_day) == label and weekly_price(by_day) == weekly


def test_no_day_price_is_made_up() -> None:
    assert day_prices(MUSIC, [s("Week 1 (residential)", 1675), s("Week 1 (commuter)", None)]) is None
    assert day_prices({"camp_type": "day", "is_day_camp": True, "price_per_week": 400}, [s("Week 1", 350)]) is None


RANGE = {**MUSIC, "price_per_week": None, "price_max": 1870}


@pytest.mark.parametrize("camp, sessions, label, weekly", [
    (RANGE, [s("Week 1", 1870), s("Week 1 (commuter)", 1560)], "$1,870 per session", None),
    ({**RANGE, "price_per": "week"}, [s("Week 1", 1870), s("Week 1 (commuter)", 1050)], "$1,870/week", 1870),
    # The listing's own weekly price is the overnight one, and no overnight price is made up.
    (MUSIC, [s("Both weeks (residential)", 3500, BOTH), s("Week 1 (commuter)", 1050)], "$1,675/week", 1675),
    (RANGE, [s("Week 1", None), s("Week 1 (commuter)", 1050)], "$1,050 to $1,870 per session", None),
])
def test_the_overnight_price_comes_from_the_overnight_sessions(
    camp: dict[str, Any], sessions: list[dict[str, Any]], label: str, weekly: float | None,
) -> None:
    overnight = {**camp, **(overnight_prices(camp, sessions) or {})}
    assert price_label(overnight) == label and weekly_price(overnight) == weekly


CAMP = "dddddddd-1111-0000-0000-000000000001"


@pytest.fixture
def music(db: Any) -> Any:
    db.table("camps").insert({**MUSIC, "id": CAMP, "name": "Music", "city": "Kingston", "state": "RI", "zip": "02881",
                              "is_active": True}).execute()
    db.table("sessions").insert([{**x, "id": f"dddddddd-1111-0000-0000-00000000001{i}", "camp_id": CAMP}
                                 for i, x in enumerate(MUSIC_SESSIONS)]).execute()
    return db


@pytest.mark.parametrize("filters, label", [
    ({"camp_type": "day"}, "$1,050 to $1,200/week"),
    ({"day_only": True}, "$1,050 to $1,200/week"),
    ({"camp_type": "sleepaway"}, "$1,675/week"),
    ({"camp_type": "sleepaway", "day_only": True}, "$1,675/week"),
    ({}, "$1,675/week"),
    ({"camp_type": "day", "max_price_per_week": 1100}, "$1,050 to $1,200/week"),
    ({"camp_type": "day", "max_price_per_week": 1000}, None),
    ({"camp_type": "sleepaway", "max_price_per_week": 1100}, None),
])
async def test_search_shows_and_budgets_by_the_price_asked_for(music: Any, filters: dict[str, Any], label: str | None) -> None:
    rows = await search_camps(music, location="Kingston, RI", **filters)
    assert [to_search_result(r).price_label for r in rows] == ([label] if label else [])


@pytest.mark.parametrize("filters, label", [
    ({"camp_type": "sleepaway"}, "$1,675/week"),
    ({"camp_type": "sleepaway", "max_price_per_week": 1100}, None),
    ({"camp_type": "day", "max_price_per_week": 1100}, "$1,050 to $1,200/week"),
    ({}, "$1,050 to $1,675/week"),
])
async def test_a_weekly_range_is_split_by_the_kind_asked_for(music: Any, filters: dict[str, Any], label: str | None) -> None:
    music.table("camps").update({"price_per_week": None, "price_max": 1675, "price_per": "week"}).eq("id", CAMP).execute()
    rows = await search_camps(music, location="Kingston, RI", **filters)
    assert [to_search_result(r).price_label for r in rows] == ([label] if label else [])


def test_the_camp_page_gives_both(music: Any) -> None:
    detail = get_camp_detail(CAMP)
    assert detail.price_per_week == 1675 and detail.day_price_label == "$1,050 to $1,200/week"


async def test_the_migration_matches_the_dataset_and_lands_once(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        sql = MIGRATION.read_text()
        slugs = ("camp-hochelaga-south-hero", "dean-summer-arts-institute")
        hochelaga, dean = (import_real.camp_id(x) for x in slugs)
        records = [r for r in import_real.load_dataset(import_real.DATA_DIR) if r[1]["slug"] in slugs]
        for statement in import_real.to_sql(*import_real.build_rows(records)):
            await migrated.execute(statement)
        read = ("SELECT id::text, camp_id::text, name, start_date, end_date, length_days, length_weeks, price, availability "
                "FROM sessions WHERE camp_id = ANY($1::uuid[]) ORDER BY id")
        want = await migrated.fetch(read, [hochelaga, dean])
        assert len(want) == 23

        async def as_it_was() -> None:
            await migrated.execute("UPDATE sessions SET price = NULL WHERE camp_id = $1", hochelaga)
            await migrated.execute("DELETE FROM sessions WHERE camp_id = $1", dean)
            await migrated.execute("INSERT INTO sessions (camp_id, name, start_date, end_date, price) "
                                   "VALUES ($1, 'Dance Intensive', '2026-07-26', '2026-08-02', 1800)", dean)
            await migrated.execute("UPDATE camps SET season_year = 2026 WHERE id = $1", dean)
            await migrated.execute("DELETE FROM listing_changes WHERE camp_id = ANY($1::uuid[])", [hochelaga, dean])

        changes = "SELECT count(*) FROM listing_changes WHERE camp_id = ANY($1::uuid[])"
        await as_it_was()
        for _ in range(2):
            await migrated.execute(sql)
        assert await migrated.fetch(read, [hochelaga, dean]) == want
        assert await migrated.fetchval("SELECT season_year FROM camps WHERE id = $1", dean) == 2027
        assert await migrated.fetchval(changes, [hochelaga, dean]) == 2

        await as_it_was()
        await migrated.execute("UPDATE camps SET verification_status = 'camp_verified' WHERE id = ANY($1::uuid[])", [hochelaga, dean])
        before = await migrated.fetch(read, [hochelaga, dean])
        await migrated.execute(sql)
        assert await migrated.fetch(read, [hochelaga, dean]) == before
        assert await migrated.fetchval(changes, [hochelaga, dean]) == 0
    finally:
        await tx.rollback()

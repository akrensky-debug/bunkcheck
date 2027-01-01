"""The database refuses camp facts that can't be true (migration 0077)."""
from __future__ import annotations

from datetime import date

import asyncpg
import pytest

CAMP = "INSERT INTO camps (name, slug, camp_type, city, state, zip, location, website_url{cols}) VALUES ('Rule Camp', 'rule-camp', 'day', 'Providence', 'RI', '02903', 'SRID=4326;POINT(-71.41 41.82)', 'https://rule.example'{vals}) RETURNING id"

BAD_CAMPS = {
    "camps_ages_sane": {"age_min": 12, "age_max": 8},
    "camps_grades_sane": {"grade_min": 3, "grade_max": 14},
    "camps_prices_sane": {"price_per_week": -5},
    "camps_season_year_sane": {"season_year": 207},
    "camps_reviews_sane": {"parent_review_avg": 7},
}


def camp_sql(**fields: object) -> str:
    cols = "".join(f", {k}" for k in fields)
    vals = "".join(f", {v!r}" for v in fields.values())
    return CAMP.format(cols=cols, vals=vals)


@pytest.mark.parametrize("rule,fields", BAD_CAMPS.items())
async def test_a_camp_fact_that_cant_be_true_is_refused(migrated: asyncpg.Connection, rule: str, fields: dict) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        with pytest.raises(asyncpg.CheckViolationError, match=rule):
            await migrated.fetchval(camp_sql(**fields))
    finally:
        await tx.rollback()


async def test_sessions_and_windows_keep_their_order(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        camp = await migrated.fetchval(camp_sql(age_min=5, age_max=12, grade_min=-1, grade_max=6, price_per_week=400))
        ok = "INSERT INTO sessions (camp_id, name, start_date, end_date, price) VALUES ($1, 'Week', $2, $3, $4)"
        await migrated.execute(ok, camp, date(2027, 7, 5), date(2027, 7, 9), 400)        # a normal week, pre-K included
        for start, end, price, rule in [(date(2027, 7, 9), date(2027, 7, 5), 400, "sessions_dates_in_order"),
                                        (date(2027, 7, 5), date(2027, 7, 9), -1, "sessions_price_sane")]:
            sp = migrated.transaction()
            await sp.start()
            with pytest.raises(asyncpg.CheckViolationError, match=rule):
                await migrated.execute(ok, camp, start, end, price)
            await sp.rollback()
        with pytest.raises(asyncpg.CheckViolationError, match="registration_windows_in_order"):
            await migrated.execute("INSERT INTO registration_windows (camp_id, opens_at, closes_at) "
                                   "VALUES ($1, '2027-01-12 09:00-05', '2027-01-01 09:00-05')", camp)
    finally:
        await tx.rollback()

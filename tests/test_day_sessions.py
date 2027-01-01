"""The day sessions added to four overnight listings, and the two new day camp listings."""

from __future__ import annotations

from pathlib import Path

import asyncpg

from campfinder.seed import import_real
from campfinder.services.camp_types import is_day_session

MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_day_sessions.sql"))
NEW = ("camp-jori-day-camp-wakefield", "camp-aldersgate-day-camp-north-scituate")
BOTH = {"andover-summer-session-andover": 3, "camp-ivy-miss-porters-school-farmington": 2,
        "quinnipiac-university-pre-college-summer-programs-hamden": 15, "brown-pre-college-programs-providence": 11}
SESSIONS = ("SELECT id::text, camp_id::text, name, start_date, end_date, length_days, length_weeks, price FROM sessions "
            "WHERE camp_id = ANY($1::uuid[]) ORDER BY id")


def test_only_the_day_sessions_read_as_day() -> None:
    camps = {c["slug"]: c for _, c in import_real.load_dataset()}
    for slug, count in BOTH.items():
        camp = {**camps[slug], "is_day_camp": True, "is_sleepaway": True}
        day = [s for s in camp["sessions"] if is_day_session(camp, s)]
        assert len(day) == count, slug
        assert max(s["price"] for s in day) < max(s["price"] for s in camp["sessions"]), slug


async def test_the_migration_matches_the_dataset_and_lands_once(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        sql = MIGRATION.read_text()
        records = [r for r in import_real.load_dataset() if r[1]["slug"] in (*NEW, *BOTH)]
        for statement in import_real.to_sql(*import_real.build_rows(records)):
            await migrated.execute(statement)
        ids = [import_real.camp_id(r[1]["slug"]) for r in records]
        both = [import_real.camp_id(s) for s in BOTH]
        want = await migrated.fetch(SESSIONS, ids)

        async def as_it_was() -> None:
            await migrated.execute("DELETE FROM camps WHERE id = ANY($1::uuid[])", [import_real.camp_id(s) for s in NEW])
            await migrated.execute("DELETE FROM sessions WHERE camp_id = ANY($1::uuid[]) AND name ~ '(commuter|day camper)'", both)
            await migrated.execute("UPDATE camps SET is_day_camp = FALSE WHERE id = ANY($1::uuid[])", both)
            await migrated.execute("DELETE FROM listing_changes WHERE camp_id = ANY($1::uuid[])", ids)

        changes = "SELECT count(*) FROM listing_changes WHERE camp_id = ANY($1::uuid[])"
        await as_it_was()
        for _ in range(2):
            await migrated.execute(sql)
        assert await migrated.fetch(SESSIONS, ids) == want
        assert await migrated.fetchval("SELECT count(*) FROM camps WHERE id = ANY($1::uuid[]) AND is_day_camp AND is_active", ids) == 6
        assert await migrated.fetchval(changes, both) == 7  # four marked, three given sessions

        await as_it_was()
        await migrated.execute("UPDATE camps SET verification_status = 'camp_verified' WHERE id = ANY($1::uuid[])", both)
        before = await migrated.fetch(SESSIONS, both)
        await migrated.execute(sql)
        assert await migrated.fetch(SESSIONS, both) == before and await migrated.fetchval(changes, both) == 0
    finally:
        await tx.rollback()

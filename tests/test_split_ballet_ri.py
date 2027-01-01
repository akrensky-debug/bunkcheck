"""Ballet RI's Intensive offers housing and its Intensive Jr. doesn't, so each has its own listing."""

from __future__ import annotations

from pathlib import Path

import asyncpg

from campfinder.seed import import_real

MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_split_ballet_ri.sql"))
INTENSIVE, JR = "ballet-ri-summer-dance-intensive-providence", "ballet-ri-summer-dance-intensive-jr-providence"
OLD_NAME = "Ballet RI Summer Dance Intensive and Intensive Jr."
CAMPS = ("SELECT id::text, name, age_min, age_max, price_min, price_max, description_short, is_day_camp, is_sleepaway "
         "FROM camps WHERE id = ANY($1::uuid[]) ORDER BY id")
SESSIONS = "SELECT id::text, camp_id::text, name, price FROM sessions WHERE camp_id = ANY($1::uuid[]) ORDER BY id"


async def test_the_migration_matches_the_dataset_and_lands_once(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        sql = MIGRATION.read_text()
        records = {r[1]["slug"]: r for r in import_real.load_dataset() if r[1]["slug"] in (INTENSIVE, JR)}
        intensive, jr = (import_real.camp_id(x) for x in (INTENSIVE, JR))
        ids = [intensive, jr]
        for statement in import_real.to_sql(*import_real.build_rows(list(records.values()))):
            await migrated.execute(statement)
        want = (await migrated.fetch(CAMPS, ids), await migrated.fetch(SESSIONS, ids))
        by_id = {r["id"]: r for r in want[0]}
        assert by_id[intensive]["is_sleepaway"] and by_id[intensive]["age_min"] == 12
        assert by_id[jr]["is_day_camp"] and not by_id[jr]["is_sleepaway"]

        async def as_it_was() -> None:
            await migrated.execute("DELETE FROM camps WHERE id = $1", jr)
            await migrated.execute("DELETE FROM listing_changes WHERE camp_id = $1", intensive)
            await migrated.execute("UPDATE camps SET name = $2, age_min = 8, price_min = 1500, description_short = 'Both' "
                                   "WHERE id = $1", intensive, OLD_NAME)
            for s in records[JR][1]["sessions"]:
                await migrated.execute(
                    "INSERT INTO sessions (id, camp_id, name, start_date, end_date, price) "
                    "VALUES ($1, $2, $3, $4::text::date, $5::text::date, $6)",
                    import_real.session_id(INTENSIVE, s), intensive, s["name"], s["start_date"], s["end_date"], s["price"])

        changes = "SELECT count(*) FROM listing_changes WHERE camp_id = $1"
        await as_it_was()
        assert await migrated.fetchval("SELECT count(*) FROM sessions WHERE camp_id = $1", intensive) == 4
        for _ in range(2):
            await migrated.execute(sql)
        assert (await migrated.fetch(CAMPS, ids), await migrated.fetch(SESSIONS, ids)) == want
        assert await migrated.fetchval(changes, intensive) == 4

        await as_it_was()
        await migrated.execute("UPDATE camps SET verification_status = 'camp_verified' WHERE id = $1", intensive)
        before = (await migrated.fetch(CAMPS, [intensive]), await migrated.fetch(SESSIONS, [intensive]))
        await migrated.execute(sql)
        assert (await migrated.fetch(CAMPS, [intensive]), await migrated.fetch(SESSIONS, [intensive])) == before
        assert await migrated.fetchval(changes, intensive) == 0
    finally:
        await tx.rollback()

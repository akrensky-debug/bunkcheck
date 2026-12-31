"""Four Roger Williams camps become overnight camps, on a real Postgres, run twice."""

from __future__ import annotations

from pathlib import Path

import asyncpg

from campfinder.seed import import_real

MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_rwu_overnight_camps.sql"))
SLUGS = ["marine-biology-camp-bristol", "rwu-construction-management-camp-bristol",
         "rwu-entrepreneurship-summer-camp-bristol", "rwu-high-school-summer-academy-in-architecture-bristol"]


async def test_the_camps_turn_overnight_once_and_a_confirmed_one_is_left_alone(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        records = [r for r in import_real.load_dataset(import_real.DATA_DIR) if r[1]["slug"] in SLUGS]
        assert [r[1]["camp_type"] for r in records] == ["sleepaway"] * 4
        for statement in import_real.to_sql(*import_real.build_rows(records)):
            await migrated.execute(statement)
        ids = [import_real.camp_id(s) for s in SLUGS]
        await migrated.execute("UPDATE camps SET camp_type = 'specialty', is_sleepaway = FALSE, is_specialty = TRUE "
                               "WHERE id = ANY($1::uuid[])", ids)
        await migrated.execute("UPDATE camps SET verification_status = 'camp_verified' WHERE id = $1", ids[0])
        await migrated.execute("DELETE FROM listing_changes WHERE camp_id = ANY($1::uuid[])", ids)
        for _ in range(2):
            await migrated.execute(MIGRATION.read_text())

        rows = await migrated.fetch("SELECT id::text, camp_type, is_sleepaway, is_specialty, is_day_camp FROM camps "
                                    "WHERE id = ANY($1::uuid[])", ids)
        assert {r["id"]: tuple(r)[1:] for r in rows} == {
            ids[0]: ("specialty", False, True, False), **{i: ("sleepaway", True, False, False) for i in ids[1:]}}
        assert await migrated.fetchval("SELECT count(*) FROM listing_changes WHERE camp_id = ANY($1::uuid[])", ids) == 3
    finally:
        await tx.rollback()

"""The recheck migration on a real Postgres: the first owner batch, re-read on 30 December, applied twice."""

from __future__ import annotations

from pathlib import Path

import asyncpg

from campfinder.seed import import_real

MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_first_owner_batch_rechecked.sql"))
SLUGS = {"camp-jori-overnight", "mach-1-soccer-camps-north-smithfield", "cast-no-shadows-stables-summer-camp-hopkinton"}


async def test_the_recheck_opens_three_camps_and_adds_the_returning_price_once(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        records = [r for r in import_real.load_dataset(import_real.DATA_DIR) if r[1]["slug"] in SLUGS]
        for statement in import_real.to_sql(*import_real.build_rows(records)):
            await migrated.execute(statement)
        # Production had only the first Mini 2 price.
        await migrated.execute("DELETE FROM sessions WHERE name = '2 Week - Mini 2 (returning campers)'")
        for _ in range(2):
            await migrated.execute(MIGRATION.read_text())
        rows = await migrated.fetch("SELECT s.name, s.price, s.availability FROM sessions s JOIN camps c ON c.id = s.camp_id "
                                    "WHERE c.slug = ANY($1)", list(SLUGS))
        assert len(rows) == 7 + 4 + 8 and {r["availability"] for r in rows} == {"open"}
        assert sorted(int(r["price"]) for r in rows if "Mini 2" in r["name"]) == [4148, 4648]
        assert await migrated.fetchval("SELECT count(*) FROM listing_changes l JOIN camps c ON c.id = l.camp_id "
                                       "WHERE l.field_name = 'session_added' AND c.slug = 'camp-jori-overnight'") == 1
    finally:
        await tx.rollback()

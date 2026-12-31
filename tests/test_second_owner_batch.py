"""The second owner batch, checked on 31 December 2026: the migration on a real Postgres, run twice."""

from __future__ import annotations

from pathlib import Path

import asyncpg

from campfinder.seed import import_real

MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_second_owner_batch_checked.sql"))
SLUGS = ["theater-camp-in-lincoln-woods-state-park-lincoln", "courage-quest-summer-camp-kingston",
         "newport-jazz-summer-camp-newport", "uri-summer-music-academy-kingston",
         "rwu-s-forensic-science-summer-camp-bristol", "rwu-high-school-summer-academy-in-architecture-bristol",
         "summer-camp-at-newport-art-museum-newport", "brown-pre-college-programs-providence",
         "risd-pre-college-providence", "summer-at-st-andrews-barrington"]


async def test_ten_camps_are_checked_and_the_fixes_land_once(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        records = [r for r in import_real.load_dataset(import_real.DATA_DIR) if r[1]["slug"] in SLUGS]
        assert len(records) == 10
        for statement in import_real.to_sql(*import_real.build_rows(records)):
            await migrated.execute(statement)
        # Back to what production had: last summer's prices, no commuter sessions, nothing checked.
        sa = await migrated.fetchval("SELECT id FROM camps WHERE slug = 'summer-at-st-andrews-barrington'")
        # Only the Voyager weeks: the other programs came with the next migration.
        await migrated.execute("DELETE FROM sessions WHERE camp_id = $1 AND name NOT LIKE 'Voyager:%'", sa)
        await migrated.execute("UPDATE sessions SET price = CASE price WHEN 415 THEN 385 ELSE 305 END WHERE camp_id = $1", sa)
        await migrated.execute("UPDATE camps SET price_per_week = 385, price_min = 255, price_max = 455 WHERE id = $1", sa)
        await migrated.execute("DELETE FROM sessions WHERE name LIKE '%(commuter)' AND camp_id = "
                               "(SELECT id FROM camps WHERE slug = 'uri-summer-music-academy-kingston')")
        await migrated.execute("UPDATE camps SET verification_status = 'unverified' WHERE slug = ANY($1)", SLUGS)
        ids = [r["id"] for r in await migrated.fetch("SELECT id FROM camps WHERE slug = ANY($1)", SLUGS)]
        await migrated.execute("DELETE FROM registration_windows WHERE camp_id = ANY($1)", ids)
        await migrated.execute("DELETE FROM listing_changes WHERE camp_id = ANY($1)", ids)

        await migrated.execute(MIGRATION.read_text())
        logged = await migrated.fetchval("SELECT count(*) FROM listing_changes WHERE camp_id = ANY($1)", ids)
        await migrated.execute(MIGRATION.read_text())
        assert await migrated.fetchval("SELECT count(*) FROM listing_changes WHERE camp_id = ANY($1)", ids) == logged

        status = await migrated.fetch("SELECT DISTINCT verification_status FROM camps WHERE slug = ANY($1)", SLUGS)
        assert [r[0] for r in status] == ["team_verified"]
        prices = await migrated.fetch("SELECT price FROM sessions WHERE camp_id = $1", sa)
        assert sorted(int(r["price"]) for r in prices) == [330] + [415] * 6
        music = await migrated.fetch("SELECT s.price, s.availability FROM sessions s JOIN camps c ON c.id = s.camp_id "
                                     "WHERE c.slug = 'uri-summer-music-academy-kingston'")
        assert sorted(int(r["price"]) for r in music) == [1050, 1200, 1675, 1875, 2250, 3500]
        assert {r["availability"] for r in music} == {"open"}
        opens = await migrated.fetch("SELECT to_char(opens_at AT TIME ZONE 'America/New_York', 'YYYY-MM-DD HH24:MI') AS at "
                                     "FROM registration_windows WHERE camp_id = ANY($1) AND verified ORDER BY opens_at", ids)
        assert [r["at"] for r in opens] == ["2026-11-04 00:00", "2027-01-13 17:30", "2027-01-27 00:00", "2027-02-01 09:00"]
    finally:
        await tx.rollback()

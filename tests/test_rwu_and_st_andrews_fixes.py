"""RWU Forensic Science as an overnight camp and St. Andrew's other 2027 programs, on a real Postgres, run twice."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import asyncpg

from campfinder.seed import import_real

MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_rwu_overnight_and_st_andrews_sessions.sql"))
RWU, ST_ANDREWS = "rwu-s-forensic-science-summer-camp-bristol", "summer-at-st-andrews-barrington"


async def _before(db: asyncpg.Connection) -> tuple[str, str]:
    """Both camps as production had them: a specialty program, and only the Voyager weeks."""
    records = [r for r in import_real.load_dataset(import_real.DATA_DIR) if r[1]["slug"] in (RWU, ST_ANDREWS)]
    for statement in import_real.to_sql(*import_real.build_rows(records)):
        await db.execute(statement)
    rwu, sa = import_real.camp_id(RWU), import_real.camp_id(ST_ANDREWS)
    await db.execute("UPDATE camps SET camp_type = 'specialty', is_sleepaway = FALSE, is_specialty = TRUE WHERE id = $1", rwu)
    await db.execute("UPDATE camps SET price_max = 495 WHERE id = $1", sa)
    await db.execute("DELETE FROM sessions WHERE camp_id = $1 AND name NOT LIKE 'Voyager:%'", sa)
    await db.execute("DELETE FROM listing_changes WHERE camp_id = ANY($1::uuid[])", [rwu, sa])
    return rwu, sa


async def test_the_migration_matches_the_dataset_and_lands_once(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        rwu, sa = await _before(migrated)
        for _ in range(2):
            await migrated.execute(MIGRATION.read_text())

        camp = await migrated.fetchrow("SELECT camp_type, is_sleepaway, is_specialty, is_day_camp FROM camps WHERE id = $1", rwu)
        assert tuple(camp) == ("sleepaway", True, False, False)
        assert await migrated.fetchval("SELECT price_max FROM camps WHERE id = $1", sa) == 485

        record = next(c for _, c in import_real.load_dataset(import_real.DATA_DIR) if c["slug"] == ST_ANDREWS)
        rows = await migrated.fetch("SELECT id::text, name, start_date, end_date, price, length_days FROM sessions WHERE camp_id = $1", sa)
        assert {(r["id"], r["name"], str(r["start_date"]), str(r["end_date"]), int(r["price"])) for r in rows} == {
            (import_real.session_id(ST_ANDREWS, s), s["name"], s["start_date"], s["end_date"], s["price"]) for s in record["sessions"]}
        assert len(rows) == 42 and all(r["length_days"] == (r["end_date"] - r["start_date"]).days + 1 for r in rows)

        logged = await migrated.fetch("SELECT field_name, count(*) AS n FROM listing_changes "
                                      "WHERE camp_id = ANY($1::uuid[]) GROUP BY 1", [rwu, sa])
        assert {r["field_name"]: r["n"] for r in logged} == {"camp_type": 1, "price_max": 1, "session_added": 35}
    finally:
        await tx.rollback()


async def test_a_listing_the_owner_confirmed_is_left_alone(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        rwu, sa = await _before(migrated)
        await migrated.execute("UPDATE camps SET verification_status = 'camp_verified' WHERE id = ANY($1::uuid[])", [rwu, sa])
        await migrated.execute(MIGRATION.read_text())
        assert await migrated.fetchval("SELECT count(*) FROM listing_changes WHERE camp_id = ANY($1::uuid[])", [rwu, sa]) == 0
        assert await migrated.fetchval("SELECT count(*) FROM sessions WHERE camp_id = $1", sa) == 7
    finally:
        await tx.rollback()


def test_every_st_andrews_session_is_a_2027_camp_week() -> None:
    """The site mixes two summers. 2026 dates land on the wrong weekdays in 2027."""
    record = next(c for _, c in import_real.load_dataset(import_real.DATA_DIR) if c["slug"] == ST_ANDREWS)
    for s in record["sessions"]:
        start, end = date.fromisoformat(s["start_date"]), date.fromisoformat(s["end_date"])
        assert end.weekday() == 4, s["name"]
        assert start.weekday() == 0 or start == date(2027, 7, 6), s["name"]

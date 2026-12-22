"""Migration 0057 on a real Postgres: the ticked dates load, once per camp, and two stay unticked."""

from __future__ import annotations

from pathlib import Path

import asyncpg

from campfinder.seed import import_real
from campfinder.seed.registration_windows import load_windows

MIGRATION = Path(__file__).resolve().parents[1] / "migrations" / "0057_registration_windows_checked.sql"
UNCONFIRMED = {"camp-jack", "kidstock-creative-theater-summerstage-winchester"}


async def test_the_december_check_ticks_every_date_but_two(migrated: asyncpg.Connection) -> None:
    wanted = {w["slug"] for w in load_windows()}
    tx = migrated.transaction()
    await tx.start()
    try:
        # The first camps were loaded by hand, not by a migration, so a fresh database lacks them.
        records = [r for r in import_real.load_dataset(import_real.DATA_DIR) if r[1]["slug"] in wanted]
        for statement in import_real.to_sql(*import_real.build_rows(records)):
            await migrated.execute(statement)
        await migrated.execute(MIGRATION.read_text())
        rows = await migrated.fetch(
            "SELECT c.slug, w.verified, w.notes FROM registration_windows w JOIN camps c ON c.id = w.camp_id "
            "WHERE w.session_id IS NULL")
        slugs = [r["slug"] for r in rows]
        assert len(slugs) == len(set(slugs)), "one camp-wide date per camp"
        assert wanted <= set(slugs)
        assert {r["slug"] for r in rows if not r["verified"]} == UNCONFIRMED
        # A session's check never reads as a person's.
        assert all("not by a person" in r["notes"] for r in rows if "Claude session" in r["notes"])
    finally:
        await tx.rollback()

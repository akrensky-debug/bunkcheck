"""Listing links that answered 404, replaced with each camp's current page: on a real Postgres, run twice."""

from __future__ import annotations

from pathlib import Path

import asyncpg

from campfinder.seed import import_real

MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_fix_broken_listing_links.sql"))

# slug -> {field: the old, broken link}
OLD = {
    "arnold-s-gymnastics-academy-summer-camp-mansfield": {
        "website_url": "https://www.arnoldsgymnastics.com/camps",
        "registration_url": "https://www.arnoldsgymnastics.com/portal/summer-camp"},
    "saunderstown-yacht-club-junior-sailing-saunderstown": {
        "website_url": "https://saunderstownyachtclub.org/home-public/junior-sailing-public/"},
    "camp-clearbrook-framingham": {"website_url": "https://www.metrowestymca.org/camp/camp-clearbrook"},
    "camp-ocp-ocp-summer-program-framingham": {"website_url": "https://www.metrowestymca.org/camp/camp-ocp"},
    "danforth-summer-arts-framingham": {
        "website_url": "https://danforth.framingham.edu/learn-create/children-summer-arts/"},
}


def _records() -> dict[str, dict]:
    return {c["slug"]: c for _, c in import_real.load_dataset(import_real.DATA_DIR) if c["slug"] in OLD}


async def _before(db: asyncpg.Connection) -> list[str]:
    """The five camps as production had them: the broken links, and no changes logged."""
    records = [r for r in import_real.load_dataset(import_real.DATA_DIR) if r[1]["slug"] in OLD]
    for statement in import_real.to_sql(*import_real.build_rows(records)):
        await db.execute(statement)
    ids = [import_real.camp_id(s) for s in OLD]
    for slug, fields in OLD.items():
        for field, url in fields.items():
            await db.execute(f"UPDATE camps SET {field} = $1 WHERE id = $2", url, import_real.camp_id(slug))
    await db.execute("DELETE FROM listing_changes WHERE camp_id = ANY($1::uuid[])", ids)
    return ids


async def test_the_migration_matches_the_dataset_and_lands_once(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        ids = await _before(migrated)
        for _ in range(2):
            await migrated.execute(MIGRATION.read_text())

        for slug, record in _records().items():
            cid = import_real.camp_id(slug)
            camp = await migrated.fetchrow("SELECT website_url, registration_url, sources FROM camps WHERE id = $1", cid)
            assert camp["website_url"] == record["website_url"] and camp["registration_url"] == record["registration_url"]
            for field in OLD[slug]:
                assert record[field] in camp["sources"], slug
                src = await migrated.fetchrow("SELECT source_url, last_verified FROM field_sources "
                                              "WHERE camp_id = $1 AND field_name = $2", cid, field)
                assert src["source_url"] == record[field] and str(src["last_verified"])[:10] == "2026-12-31"

        logged = await migrated.fetch("SELECT field_name, old_value #>> '{}' AS old FROM listing_changes "
                                      "WHERE camp_id = ANY($1::uuid[])", ids)
        assert sorted((r["field_name"], r["old"]) for r in logged) == sorted(
            (f, url) for fields in OLD.values() for f, url in fields.items())
    finally:
        await tx.rollback()


async def test_a_listing_the_owner_confirmed_is_left_alone(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        ids = await _before(migrated)
        await migrated.execute("UPDATE camps SET verification_status = 'camp_verified' WHERE id = ANY($1::uuid[])", ids)
        await migrated.execute(MIGRATION.read_text())
        assert await migrated.fetchval("SELECT count(*) FROM listing_changes WHERE camp_id = ANY($1::uuid[])", ids) == 0
        clearbrook = import_real.camp_id("camp-clearbrook-framingham")
        assert await migrated.fetchval("SELECT website_url FROM camps WHERE id = $1", clearbrook) == \
            OLD["camp-clearbrook-framingham"]["website_url"]
    finally:
        await tx.rollback()


def test_the_dataset_no_longer_has_the_broken_links() -> None:
    for slug, record in _records().items():
        for field, url in OLD[slug].items():
            assert record[field] != url, slug


HOLLY_HILL = "holly-hill-farm-summer-programs-cohasset"
HOLLY_HILL_OLD = "https://hollyhillfarmprogramregistration.org"
HOLLY_HILL_MIGRATION = next((Path(__file__).resolve().parents[1] / "migrations").glob("*_holly_hill_registration_link.sql"))


async def test_holly_hill_gets_the_farms_own_registration_site_once(migrated: asyncpg.Connection) -> None:
    tx = migrated.transaction()
    await tx.start()
    try:
        records = [r for r in import_real.load_dataset(import_real.DATA_DIR) if r[1]["slug"] == HOLLY_HILL]
        for statement in import_real.to_sql(*import_real.build_rows(records)):
            await migrated.execute(statement)
        cid = import_real.camp_id(HOLLY_HILL)
        await migrated.execute("UPDATE camps SET registration_url = $1 WHERE id = $2", HOLLY_HILL_OLD, cid)
        await migrated.execute("DELETE FROM listing_changes WHERE camp_id = $1", cid)
        for _ in range(2):
            await migrated.execute(HOLLY_HILL_MIGRATION.read_text())

        new = records[0][1]["registration_url"]
        assert new != HOLLY_HILL_OLD and "myrec.com" in new
        assert await migrated.fetchval("SELECT registration_url FROM camps WHERE id = $1", cid) == new
        assert await migrated.fetchval("SELECT source_url FROM field_sources WHERE camp_id = $1 "
                                       "AND field_name = 'registration_url'", cid) == new
        logged = await migrated.fetch("SELECT field_name, old_value #>> '{}' AS old FROM listing_changes WHERE camp_id = $1", cid)
        assert [(r["field_name"], r["old"]) for r in logged] == [("registration_url", HOLLY_HILL_OLD)]
    finally:
        await tx.rollback()

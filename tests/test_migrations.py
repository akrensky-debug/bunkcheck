"""The migrations apply cleanly, once, and create every table the code uses."""

from __future__ import annotations

import re
from pathlib import Path

import asyncpg
import pytest

from campfinder.migrate import MIGRATIONS_DIR, apply_migrations, list_migration_files

CODE_DIR = Path(__file__).resolve().parent.parent / "campfinder"


def tables_used_in_code() -> set[str]:
    found: set[str] = set()
    for path in CODE_DIR.rglob("*.py"):
        found.update(re.findall(r'\.table\(\s*"([a-z_]+)"\s*\)', path.read_text()))
    return found


async def test_migrations_apply_once(migrated: asyncpg.Connection) -> None:
    # The fixture already applied everything; a second run is a no-op.
    assert await apply_migrations(migrated) == []
    versions = {r["version"] for r in await migrated.fetch("SELECT version FROM schema_migrations")}
    assert versions == {p.name for p in list_migration_files()}


async def test_every_table_the_code_uses_exists(migrated: asyncpg.Connection) -> None:
    rows = await migrated.fetch("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
    missing = tables_used_in_code() - {r["tablename"] for r in rows}
    assert not missing, f"tables used in code but not created by migrations: {sorted(missing)}"


async def test_no_leads_or_pro_plan(migrated: asyncpg.Connection) -> None:
    """Phase 1: no table of parent leads, no paid plan (migration 0013)."""
    assert await migrated.fetchval("SELECT to_regclass('public.leads')") is None
    cols = {r["column_name"] for r in await migrated.fetch(
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'camp_ownership'")}
    assert "plan" in cols and not {"stripe_customer_id", "plan_started_at"} & cols
    camp = await migrated.fetchval(
        "INSERT INTO camps (name, city, state, zip, camp_type, location) VALUES "
        "('Plan Camp', 'Providence', 'RI', '02906', 'day', ST_GeogFromText('POINT(-71.4 41.8)')) RETURNING id")
    tx = migrated.transaction()
    await tx.start()
    try:
        with pytest.raises(asyncpg.CheckViolationError):
            await migrated.execute("INSERT INTO camp_ownership (camp_id, email, plan) VALUES ($1, 'o@x.org', 'pro')", camp)
    finally:
        await tx.rollback()
    await migrated.execute("DELETE FROM camps WHERE id = $1", camp)


async def test_row_level_security_is_on_for_every_table(migrated: asyncpg.Connection) -> None:
    rows = await migrated.fetch(
        "SELECT relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
        "WHERE n.nspname = 'public' AND c.relkind = 'r' AND NOT c.relrowsecurity "
        "AND relname NOT IN ('spatial_ref_sys')")
    assert not rows, f"tables without row-level security: {[r['relname'] for r in rows]}"


async def test_guest_cleanup_reads_columns_that_exist(migrated: asyncpg.Connection) -> None:
    """The cleanup runs against the real schema every hour; its tests run against a fake."""
    from campfinder.services.guest_cleanup import CONTENT

    wanted = {(t, c) for t, c in CONTENT.items()} | {("inquiries", "status"), ("family_members", "family_id")}
    wanted |= {("families", c) for c in ("id", "profile", "created_at", "updated_at", "owner_user_id")}
    wanted |= {(t, "family_id") for t in CONTENT}
    have = {(r["table_name"], r["column_name"]) for r in await migrated.fetch(
        "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'public'")}
    assert not wanted - have, f"guest cleanup reads columns that don't exist: {sorted(wanted - have)}"


async def test_guest_cleanup_knows_every_table_a_family_owns(migrated: asyncpg.Connection) -> None:
    """A new table that hangs off families must be weighed by the cleanup: add it to CONTENT
    (its rows mean the family is in use) or to the short list here (they don't)."""
    from campfinder.services.guest_cleanup import CONTENT

    not_content = {"family_members",   # marks a claimed family, checked on its own
                   "ai_spend_daily"}   # bookkeeping, exists only where a conversation does
    owned = {r["relname"] for r in await migrated.fetch(
        "SELECT DISTINCT cl.relname FROM pg_constraint con JOIN pg_class cl ON cl.oid = con.conrelid "
        "WHERE con.contype = 'f' AND con.confrelid = 'public.families'::regclass")}
    assert owned == set(CONTENT) | not_content, (
        f"new: {sorted(owned - set(CONTENT) - not_content)}; gone: {sorted((set(CONTENT) | not_content) - owned)}")


def test_migration_files_are_numbered() -> None:
    names = [p.name for p in list_migration_files(Path(MIGRATIONS_DIR))]
    assert names, "no migrations found"
    for name in names:
        prefix = name.split("_", 1)[0]
        assert prefix.isdigit() and len(prefix) == 4, name


# Two numbers were used twice before this test existed. Both pairs are applied in production,
# and the runner records each file by its full name, so renaming one would run it again.
# Never add to this list: give the new file the next free number instead.
KNOWN_SHARED_NUMBERS = {
    "0031": {"0031_owner_review_link.sql", "0031_verify_wheeler_registration.sql"},
    "0040": {"0040_camp_fees_november.sql", "0040_csp_reports.sql"},
}


def number_problems(names: list[str]) -> list[str]:
    """What is wrong with these migration numbers: a number used twice, or a number skipped.
    Each problem says which number is free, because the fix is always to take it."""
    by_number: dict[str, set[str]] = {}
    for name in names:
        by_number.setdefault(name.split("_", 1)[0], set()).add(name)
    numbers = sorted(int(n) for n in by_number)
    free = f"{numbers[-1] + 1:04d}" if numbers else "0001"
    problems = [f"{n} is used by {sorted(files)}; rename the new one to {free}"
                for n, files in sorted(by_number.items())
                if len(files) > 1 and files != KNOWN_SHARED_NUMBERS.get(n)]
    problems += [f"{n:04d} is skipped" for n in range(numbers[0], numbers[-1]) if n not in set(numbers)] if numbers else []
    return problems


def test_migration_numbers_are_unique_and_unbroken() -> None:
    """A PR whose number main has since taken goes red on CI, which runs on the merge with main."""
    problems = number_problems([p.name for p in list_migration_files(Path(MIGRATIONS_DIR))])
    assert not problems, "migration numbers: " + "; ".join(problems)


def test_number_problems_names_the_free_number() -> None:
    main = ["0053_parent_checks.sql", "0054_first_owner_batch_checked.sql"]
    assert number_problems(main) == []
    assert number_problems([*main, "0054_my_branch.sql"]) == [
        "0054 is used by ['0054_first_owner_batch_checked.sql', '0054_my_branch.sql']; rename the new one to 0055"]
    assert number_problems([*main, "0056_too_far.sql"]) == ["0055 is skipped"]
    # The two historical pairs pass, but a third file on one of those numbers does not.
    old = sorted(KNOWN_SHARED_NUMBERS["0031"])
    assert number_problems(old) == []
    assert number_problems([*old, "0031_another.sql"]) != []


async def test_every_migration_is_safe_to_rerun(migrated: asyncpg.Connection) -> None:
    """The live database was built from the old schema_*.sql files before the runner existed,
    so its first run applies every migration on top of tables that are already there.
    Each one must therefore be re-runnable. Simulated here by forgetting what was applied
    and running them all again, inside a transaction that is rolled back."""
    tx = migrated.transaction()
    await tx.start()
    try:
        await migrated.execute("DELETE FROM schema_migrations")
        applied = await apply_migrations(migrated)
        assert applied == [p.name for p in list_migration_files()]
    finally:
        await tx.rollback()


def test_bad_database_url_is_reported_without_its_value(capsys) -> None:
    import asyncio

    from campfinder import migrate
    from campfinder.config import get_settings

    secret = "eyJhbGciOiJIUzI1NiJ9.secret-part.signature"
    for value, says in [("", "not set"), (secret, "API key"),
                        ("postgresql://u:[YOUR-PASSWORD]@h:5432/postgres", "[YOUR-PASSWORD]"),
                        ("postgresql://u:hunter2@[not-a-host:5432/postgres", "Could not connect")]:
        settings = get_settings()
        old, settings.database_url = settings.database_url, value
        try:
            assert asyncio.run(migrate._main([])) == 2
        finally:
            settings.database_url = old
        err = capsys.readouterr().err
        assert says in err and "secret-part" not in err and "hunter2" not in err


async def test_every_foreign_key_has_an_index(migrated: asyncpg.Connection) -> None:
    """Deleting a camp or session scans every referencing table that has no index (migration 0015)."""
    rows = await migrated.fetch("""
        SELECT c.conrelid::regclass::text AS tbl, c.conname
        FROM pg_constraint c
        WHERE c.contype = 'f' AND c.connamespace = 'public'::regnamespace
          AND NOT EXISTS (
              SELECT 1 FROM pg_index i
              WHERE i.indrelid = c.conrelid
                AND (string_to_array(i.indkey::text, ' ')::int2[])[1:array_length(c.conkey, 1)] = c.conkey)""")
    assert not rows, f"foreign keys without an index: {[(r['tbl'], r['conname']) for r in rows]}"


async def test_our_functions_pin_their_search_path(migrated: asyncpg.Connection) -> None:
    rows = await migrated.fetch("""
        SELECT p.proname FROM pg_proc p
        WHERE p.pronamespace = 'public'::regnamespace AND p.prolang = (SELECT oid FROM pg_language WHERE lanname = 'plpgsql')
          AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e')
          AND NOT coalesce(p.proconfig::text LIKE '%search_path=%', false)""")
    assert not rows, f"functions without a fixed search_path: {[r['proname'] for r in rows]}"


async def test_public_roles_reach_no_table(migrated: asyncpg.Connection) -> None:
    """Only the backend reads tables; anon and authenticated get nothing, even on a new table."""
    rows = await migrated.fetch("""
        SELECT table_name, grantee, privilege_type FROM information_schema.role_table_grants
        WHERE table_schema = 'public' AND grantee IN ('anon', 'authenticated')""")
    assert not rows, f"public roles still have table privileges: {[tuple(r) for r in rows][:10]}"


async def test_postgis_is_outside_what_the_api_serves(migrated: asyncpg.Connection) -> None:
    """In "public", PostGIS's spatial_ref_sys is writable with the anon key and can't be revoked
    on Supabase; deleting SRID 4326 breaks every distance query (migration 0000,
    tests/test_public_key.py for the attack itself)."""
    schema = await migrated.fetchval(
        "SELECT extnamespace::regnamespace::text FROM pg_extension WHERE extname = 'postgis'")
    assert schema == "extensions"
    rows = await migrated.fetch("""
        SELECT c.relname, r.rolname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        CROSS JOIN pg_roles r
        WHERE n.nspname = 'public' AND c.relkind IN ('r', 'v', 'm', 'f', 'p') AND r.rolname IN ('anon', 'authenticated')
          AND (has_table_privilege(r.oid, c.oid, 'SELECT') OR has_table_privilege(r.oid, c.oid, 'INSERT')
               OR has_table_privilege(r.oid, c.oid, 'UPDATE') OR has_table_privilege(r.oid, c.oid, 'DELETE'))""")
    assert not rows, f"the public roles reach: {[tuple(r) for r in rows]}"


async def test_a_family_delete_that_skips_the_backend_keeps_billing_records(migrated: asyncpg.Connection) -> None:
    """A delivered inquiry is a camp's billing record (migration 0059, docs/legal/retention.md)."""
    tx = migrated.transaction()
    await tx.start()
    try:
        camp = await migrated.fetchval(
            "INSERT INTO camps (name, city, state, zip, camp_type, location) VALUES "
            "('Billed Camp', 'Providence', 'RI', '02906', 'day', ST_GeogFromText('POINT(-71.4 41.8)')) RETURNING id")
        family = await migrated.fetchval("INSERT INTO families DEFAULT VALUES RETURNING id")
        inquiry = await migrated.fetchval(
            "INSERT INTO inquiries (camp_id, channel, family_id, token_hash, confirm_token_hash, expires_at, "
            "status, delivered_at, billable, price_cents) VALUES "
            "($1, 'site', $2, 'a', 'b', now(), 'delivered', now(), true, 500) RETURNING id", camp, family)
        await migrated.execute("DELETE FROM families WHERE id = $1", family)
        row = await migrated.fetchrow("SELECT family_id, billable, price_cents FROM inquiries WHERE id = $1", inquiry)
        assert row is not None and row["family_id"] is None and row["billable"] and row["price_cents"] == 500
    finally:
        await tx.rollback()

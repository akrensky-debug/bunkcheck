"""Unused guest families are removed on a schedule; everything else is left alone."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from campfinder.services import guest_cleanup
from tests.conftest import OWNER
from tests.fakes import FakeSupabase

NOW = datetime(2027, 3, 1, 12, 0, tzinfo=timezone.utc)


def ago(**kw: Any) -> str:
    return (NOW - timedelta(**kw)).isoformat()


def family(db: FakeSupabase, *, created: str, **cols: Any) -> str:
    row = {"created_at": created, "updated_at": created, **cols}
    return db.table("families").insert(row).execute().data[0]["id"]


def left(db: FakeSupabase) -> set[str]:
    return {f["id"] for f in db.tables.get("families", [])}


async def test_an_empty_guest_goes_after_a_day(db: FakeSupabase) -> None:
    old, new = family(db, created=ago(hours=25)), family(db, created=ago(hours=23))
    out = await guest_cleanup.run(NOW)
    assert out == {"empty_deleted": 1, "idle_deleted": 0, "kept_for_billing": 0}
    assert left(db) == {new} and old not in left(db)


async def test_a_used_guest_stays_until_thirty_idle_days(db: FakeSupabase) -> None:
    recent, stale = family(db, created=ago(days=40)), family(db, created=ago(days=40))
    db.table("agent_conversations").insert({"family_id": recent, "updated_at": ago(days=29)}).execute()
    db.table("agent_conversations").insert({"family_id": stale, "updated_at": ago(days=31)}).execute()
    out = await guest_cleanup.run(NOW)
    assert out["idle_deleted"] == 1 and left(db) == {recent}
    # the conversation went with the family
    assert [c["family_id"] for c in db.tables["agent_conversations"]] == [recent]


async def test_a_profile_alone_counts_as_used(db: FakeSupabase) -> None:
    kept = family(db, created=ago(days=10), profile={"home_location": "Providence, RI"})
    gone = family(db, created=ago(days=45), profile={"home_location": "Boston, MA"})
    out = await guest_cleanup.run(NOW)
    assert out == {"empty_deleted": 0, "idle_deleted": 1, "kept_for_billing": 0}
    assert left(db) == {kept} and gone not in left(db)


async def test_the_newest_activity_in_any_table_is_what_counts(db: FakeSupabase) -> None:
    fam = family(db, created=ago(days=90))
    db.table("agent_conversations").insert({"family_id": fam, "updated_at": ago(days=80)}).execute()
    db.table("plan_picks").insert({"family_id": fam, "child_name": "Maya", "week_of": "2027-07-05",
                                   "camp_id": "c1", "updated_at": ago(days=2)}).execute()
    assert (await guest_cleanup.run(NOW))["idle_deleted"] == 0 and left(db) == {fam}


async def test_a_family_with_an_account_is_never_touched(db: FakeSupabase) -> None:
    empty = family(db, created=ago(days=400), owner_user_id=OWNER)
    idle = family(db, created=ago(days=400), owner_user_id=OWNER, profile={"home_location": "Providence, RI"})
    out = await guest_cleanup.run(NOW)
    assert out == {"empty_deleted": 0, "idle_deleted": 0, "kept_for_billing": 0} and left(db) == {empty, idle}


async def test_a_family_whose_owner_account_is_gone_is_not_a_guest(db: FakeSupabase) -> None:
    """Deleting an account sets owner_user_id to null. Members mark the family as claimed."""
    fam = family(db, created=ago(days=400))
    db.table("family_members").insert({"family_id": fam, "name": "Dad", "email": "dad@example.com",
                                       "role": "co_parent"}).execute()
    assert (await guest_cleanup.run(NOW)) == {"empty_deleted": 0, "idle_deleted": 0, "kept_for_billing": 0}
    assert left(db) == {fam}


async def test_an_inquiry_that_reached_a_camp_keeps_the_family(db: FakeSupabase) -> None:
    billed, unsent = family(db, created=ago(days=200)), family(db, created=ago(days=200))
    db.table("inquiries").insert({"family_id": billed, "status": "delivered", "created_at": ago(days=190)}).execute()
    db.table("inquiries").insert({"family_id": unsent, "status": "expired", "created_at": ago(days=190)}).execute()
    out = await guest_cleanup.run(NOW)
    assert out == {"empty_deleted": 0, "idle_deleted": 1, "kept_for_billing": 1} and left(db) == {billed}


async def test_a_dry_run_counts_and_deletes_nothing(db: FakeSupabase) -> None:
    a, b = family(db, created=ago(days=3)), family(db, created=ago(days=60), profile={"notes": "x"})
    out = await guest_cleanup.run(NOW, dry_run=True)
    assert out == {"empty_deleted": 1, "idle_deleted": 1, "kept_for_billing": 0} and left(db) == {a, b}


async def test_a_family_claimed_since_the_read_survives(db: FakeSupabase, monkeypatch: Any) -> None:
    fam = family(db, created=ago(days=3))
    real = guest_cleanup._due

    def claim_then_report(sb: Any, families: Any, now: Any, out: Any) -> Any:
        due = real(sb, families, now, out)
        db.table("families").update({"owner_user_id": OWNER}).eq("id", fam).execute()   # she signs in here
        return due

    monkeypatch.setattr(guest_cleanup, "_due", claim_then_report)
    await guest_cleanup.run(NOW)
    assert left(db) == {fam}


async def test_one_run_is_capped_and_the_next_carries_on(db: FakeSupabase, monkeypatch: Any) -> None:
    monkeypatch.setattr(guest_cleanup, "MAX_PER_RUN", 2)
    for i in range(5):
        family(db, created=ago(days=5, minutes=i))
    assert (await guest_cleanup.run(NOW))["empty_deleted"] == 2 and len(left(db)) == 3
    assert (await guest_cleanup.run(NOW))["empty_deleted"] == 2 and len(left(db)) == 1
    assert (await guest_cleanup.run(NOW))["empty_deleted"] == 1 and not left(db)


async def test_kept_families_at_the_front_do_not_hide_the_ones_behind(db: FakeSupabase, monkeypatch: Any) -> None:
    """The scan pages oldest first. Old families it keeps must not stop it reaching newer empty ones."""
    monkeypatch.setattr(guest_cleanup, "_PAGE", 2)
    kept = [family(db, created=ago(days=20, minutes=i), profile={"notes": "planning"}) for i in range(5)]
    for i in range(3):
        family(db, created=ago(days=2, minutes=i))
    out = await guest_cleanup.run(NOW)
    assert out["empty_deleted"] == 3 and left(db) == set(kept)


async def test_rows_sharing_a_timestamp_are_all_seen(db: FakeSupabase, monkeypatch: Any) -> None:
    monkeypatch.setattr(guest_cleanup, "_PAGE", 2)
    for _ in range(2):
        family(db, created=ago(days=3))
    family(db, created=ago(days=2))
    assert (await guest_cleanup.run(NOW))["empty_deleted"] == 3 and not left(db)

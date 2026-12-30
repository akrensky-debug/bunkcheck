"""Search reads every camp and every session, past the 1,000 rows Supabase answers at a time."""

from __future__ import annotations

import uuid

import pytest

from campfinder.services.search import search_camps
from tests.fakes import FakeSupabase


def _db(camps: int, sessions_each: int) -> FakeSupabase:
    db = FakeSupabase()
    db.tables["camps"] = [
        {"id": str(uuid.uuid4()), "name": f"Camp {i}", "city": "Providence", "state": "RI", "camp_type": "day",
         "is_active": True, "price_per_week": 300}
        for i in range(camps)
    ]
    db.tables["sessions"] = [
        {"id": str(uuid.uuid4()), "camp_id": c["id"], "start_date": f"2027-07-{5 + k:02d}", "end_date": f"2027-07-{9 + k:02d}"}
        for c in db.tables["camps"] for k in reversed(range(sessions_each))
    ]
    return db


@pytest.mark.asyncio
@pytest.mark.parametrize(("camps", "sessions_each"), [(250, 8), (1300, 1), (40, 30)])
async def test_every_camp_comes_back_with_all_its_sessions(camps, sessions_each):
    rows = await search_camps(_db(camps, sessions_each), location="Providence, RI", limit=5000)
    assert len(rows) == camps
    assert {len(r["sessions"]) for r in rows} == {sessions_each}


@pytest.mark.asyncio
async def test_sessions_come_in_date_order():
    rows = await search_camps(_db(2, 5), location="Providence, RI")
    dates = [s["start_date"] for s in rows[0]["sessions"]]
    assert dates == sorted(dates) and len(dates) == 5

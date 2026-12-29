"""The admin overview is for admin accounts only, and never returns a token."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import asyncpg
from fastapi.testclient import TestClient

from campfinder.services import admin
from tests.conftest import CAMP, OWNER, STRANGER, h
from tests.fakes import FakeSupabase

URL = "/api/v1/admin/overview"


def seed(db: FakeSupabase) -> None:
    db.table("camps").insert({"id": CAMP, "name": "Riverside STEM Day Camp", "is_active": True}).execute()
    db.table("camps").insert({"name": "Closed Camp", "is_active": False}).execute()
    for i, state in enumerate(["RI", "RI", "MA", None]):
        db.table("hand_raisers").insert({"email": f"parent{i}@example.com", "state": state, "town": "Barrington",
                                         "kids_ages": [5, 8]}).execute()
    db.table("camp_submissions").insert({"name": "New Camp", "city": "Cranston", "state": "RI",
                                         "email": "owner@newcamp.example", "status": "pending"}).execute()
    db.table("camp_submissions").insert({"name": "Old Camp", "city": "Warwick", "state": "RI",
                                         "email": "owner@oldcamp.example", "status": "approved"}).execute()
    db.table("claim_requests").insert({"camp_id": CAMP, "email": "director@riverside.example", "status": "needs_review",
                                       "verification_token": "SECRET-CLAIM-TOKEN", "token_hash": "SECRET-HASH"}).execute()
    db.table("registration_alerts").insert({"camp_id": CAMP, "email": "mom@example.com", "token": "SECRET-ALERT-TOKEN",
                                            "confirmed_at": "2026-11-16T17:00:00+00:00"}).execute()
    now = datetime.now(timezone.utc)
    for event, age in [("search_submitted", 1), ("search_submitted", 2), ("camp_detail_viewed", 3), ("search_submitted", 30)]:
        db.table("analytics_events").insert({"event": event, "created_at": (now - timedelta(days=age)).isoformat()}).execute()


def test_it_does_not_exist_for_anyone_else(client: TestClient, db: FakeSupabase) -> None:
    seed(db)
    assert client.get(URL).status_code == 404                           # signed out
    assert client.get(URL, headers=h(STRANGER)).status_code == 404      # signed in, not an admin
    assert client.get(URL, headers=h(OWNER)).status_code == 404         # a family's owner is not an admin
    assert client.get(URL, headers={"Authorization": "Bearer nope"}).status_code == 401   # a bad session says so


def test_an_admin_sees_what_came_in(client: TestClient, db: FakeSupabase) -> None:
    seed(db)
    db.auth.admins.add(OWNER)
    res = client.get(URL, headers=h(OWNER))
    assert res.status_code == 200
    out = res.json()
    assert out["counts"] == {"waitlist": 4, "submissions_pending": 1, "claims_needing_review": 1, "alerts": 1,
                             "camps_listed": 1}
    assert out["waitlist_by_state"] == {"RI": 2, "MA": 1, "Not given": 1} and out["waitlist_shown"] == 4
    assert {w["email"] for w in out["waitlist"]} == {f"parent{i}@example.com" for i in range(4)}
    assert {s["name"] for s in out["submissions"]} == {"Old Camp", "New Camp"}
    assert set(out["waitlist"][0]) == {"email", "state", "town", "kids_ages", "created_at"}
    assert out["claims"][0]["camp_name"] == "Riverside STEM Day Camp" and "camp_id" not in out["claims"][0]
    assert out["alerts"][0]["camp_name"] == "Riverside STEM Day Camp"
    assert out["usage"] == {"days": 7, "events": {"search_submitted": 2, "camp_detail_viewed": 1}, "capped": False}


def test_no_token_ever_leaves(client: TestClient, db: FakeSupabase) -> None:
    seed(db)
    db.auth.admins.add(OWNER)
    body = client.get(URL, headers=h(OWNER)).text
    assert "SECRET" not in body
    keys: set[str] = set()

    def walk(x: Any) -> None:
        if isinstance(x, dict):
            keys.update(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(json.loads(body))
    assert not {k for k in keys if "token" in k or "hash" in k or "secret" in k}


def test_taking_the_flag_away_works_at_once(client: TestClient, db: FakeSupabase) -> None:
    db.auth.admins.add(OWNER)
    assert client.get(URL, headers=h(OWNER)).status_code == 200
    db.auth.admins.discard(OWNER)
    assert client.get(URL, headers=h(OWNER)).status_code == 404


def test_only_true_counts_as_the_flag(db: FakeSupabase, monkeypatch: Any) -> None:
    from types import SimpleNamespace

    def user_with(meta: Any) -> Any:
        return SimpleNamespace(get_user_by_id=lambda _uid: SimpleNamespace(user=SimpleNamespace(app_metadata=meta)))

    for meta in ({"bunkcheck_admin": "true"}, {"bunkcheck_admin": 1}, {}, None, {"admin": True}):
        monkeypatch.setattr(type(db.auth), "admin", property(lambda _s, m=meta: user_with(m)))
        assert admin.is_admin(OWNER) is False, meta
    monkeypatch.setattr(type(db.auth), "admin", property(lambda _s: user_with({"bunkcheck_admin": True})))
    assert admin.is_admin(OWNER) is True and admin.is_admin(None) is False


def test_it_is_not_in_the_public_route_list(client: TestClient) -> None:
    assert not [p for p in client.get("/openapi.json").json()["paths"] if "admin" in p]


async def test_it_reads_columns_that_exist(migrated: asyncpg.Connection) -> None:
    """The tests above run against a fake that returns whole rows; the real database won't."""
    wanted = {("hand_raisers", c) for c in admin.WAITLIST_COLUMNS}
    wanted |= {("camp_submissions", c) for c in admin.SUBMISSION_COLUMNS}
    wanted |= {("claim_requests", c) for c in admin.CLAIM_COLUMNS}
    wanted |= {("registration_alerts", c) for c in admin.ALERT_COLUMNS}
    wanted |= {("camps", "id"), ("camps", "name"), ("camps", "is_active"), ("camp_submissions", "status"),
               ("claim_requests", "status"), ("analytics_events", "event"), ("analytics_events", "created_at")}
    have = {(r["table_name"], r["column_name"]) for r in await migrated.fetch(
        "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'public'")}
    assert not wanted - have, f"the admin overview reads columns that don't exist: {sorted(wanted - have)}"

"""The two anonymous write routes, /submissions and /events: a ceiling per caller and on size
(docs/security.md, open forms). Before this, both took any number of writes, and /events stored
any JSON at any size."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from campfinder.routers import operators

ME = {"X-Real-IP": "203.0.113.7"}
NEIGHBOUR = {"X-Real-IP": "203.0.113.8"}
CAMP = {"name": "Sunrise Day Camp", "city": "Warwick", "state": "RI", "email": "director@sunrise.example"}


@pytest.fixture(autouse=True)
def _fresh_limits() -> None:
    operators.submissions_per_ip.clear()
    operators.events_per_ip.clear()


def rows(db: Any, table: str) -> list[dict[str, Any]]:
    return db.table(table).select("*").execute().data


# ── /events ────────────────────────────────────────────────────────────────

def test_the_sites_own_event_is_stored(client: TestClient, db: Any) -> None:
    # The shape frontend/lib/analytics.ts sends.
    event = {"event": "outbound_site_clicked", "session_id": "k3j2h1lmnop", "page": "/camps/sunrise",
             "properties": {"camp_id": "c1", "url": "https://sunrise.example/summer", "arrival_source": "claude"}}
    res = client.post("/api/v1/events", json=event, headers=ME)
    assert res.status_code == 200 and res.json() == {"ok": "1"}
    (row,) = rows(db, "analytics_events")
    assert {k: row[k] for k in event} == event


def test_an_event_over_the_size_cap_is_refused_unread(client: TestClient, db: Any) -> None:
    big = {"event": "page_view", "properties": {"junk": "x" * operators.MAX_EVENT_BYTES}}
    res = client.post("/api/v1/events", json=big, headers=ME)
    assert res.status_code == 413
    assert rows(db, "analytics_events") == []


@pytest.mark.parametrize("body", [
    {},                                              # no event name
    {"event": ""},
    {"event": "e" * 65},                             # a name is a label, not a payload
    {"event": "page_view", "page": "/" + "p" * 300},
    {"event": "page_view", "session_id": "s" * 65},
    {"event": "page_view", "properties": ["not", "an", "object"]},
    {"event": "page_view", "properties": "a string"},
])
def test_a_malformed_event_is_refused(client: TestClient, db: Any, body: dict[str, Any]) -> None:
    assert client.post("/api/v1/events", json=body, headers=ME).status_code == 422
    assert rows(db, "analytics_events") == []


def test_an_event_that_is_not_json_is_refused(client: TestClient, db: Any) -> None:
    res = client.post("/api/v1/events", content=b"event=page_view", headers={**ME, "Content-Type": "text/plain"})
    assert res.status_code == 422 and rows(db, "analytics_events") == []


def test_events_stop_at_the_limit_and_only_for_that_caller(client: TestClient, db: Any) -> None:
    for _ in range(120):
        assert client.post("/api/v1/events", json={"event": "page_view"}, headers=ME).status_code == 200
    over = client.post("/api/v1/events", json={"event": "page_view"}, headers=ME)
    assert over.status_code == 429 and over.headers["Retry-After"] == "600"
    assert len(rows(db, "analytics_events")) == 120
    # Someone else on another address is untouched.
    assert client.post("/api/v1/events", json={"event": "page_view"}, headers=NEIGHBOUR).status_code == 200


def test_callers_with_no_address_share_one_bucket(client: TestClient) -> None:
    # The test client sends no X-Real-IP, so it has no readable address: the limit fails closed.
    for _ in range(120):
        client.post("/api/v1/events", json={"event": "page_view"})
    assert client.post("/api/v1/events", json={"event": "page_view"}).status_code == 429


# ── /submissions ───────────────────────────────────────────────────────────

def test_a_camp_submits_its_listing(client: TestClient, db: Any) -> None:
    res = client.post("/api/v1/submissions", json=CAMP, headers=ME)
    assert res.status_code == 200 and res.json()["status"] == "pending"
    (row,) = rows(db, "camp_submissions")
    assert row["name"] == "Sunrise Day Camp" and row["state"] == "RI"


def test_submissions_stop_at_ten_an_hour(client: TestClient, db: Any) -> None:
    for i in range(10):
        assert client.post("/api/v1/submissions", json={**CAMP, "name": f"Camp {i}"}, headers=ME).status_code == 200
    over = client.post("/api/v1/submissions", json=CAMP, headers=ME)
    assert over.status_code == 429 and over.headers["Retry-After"] == "3600"
    assert len(rows(db, "camp_submissions")) == 10
    assert client.post("/api/v1/submissions", json=CAMP, headers=NEIGHBOUR).status_code == 200


@pytest.mark.parametrize("field,value", [
    ("name", "n" * 201),
    ("description", "d" * 5001),
    ("notes", "n" * 2001),
    ("email", "e" * 255),
    ("primary_categories", ["c"] * 21),
    ("primary_categories", ["c" * 51]),
])
def test_an_oversized_submission_is_refused(client: TestClient, db: Any, field: str, value: Any) -> None:
    assert client.post("/api/v1/submissions", json={**CAMP, field: value}, headers=ME).status_code == 422
    assert rows(db, "camp_submissions") == []


@pytest.mark.parametrize("ages", [{"age_min": -1}, {"age_max": 99}, {"age_min": 12, "age_max": 6}])
def test_a_submission_with_impossible_ages_is_refused(client: TestClient, db: Any, ages: dict[str, int]) -> None:
    assert client.post("/api/v1/submissions", json={**CAMP, **ages}, headers=ME).status_code == 422
    assert not db.tables.get("camp_submissions")

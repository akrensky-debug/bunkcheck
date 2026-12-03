"""Hearts: the first heart confirms an email; after that, one tap per camp on that device."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from fastapi.testclient import TestClient

from tests.booking.conftest import CAMP, OTHER_CAMP
from tests.booking.test_alerts import SIGNUP, link_token, local, open_window, run
from tests.fakes import FakeSupabase


def first_heart(client: TestClient, outbox: list, email: str = "mom@example.com") -> str:
    """No key yet: the email form, the confirm link, and the key the confirm page keeps."""
    assert client.post(SIGNUP, json={"email": email}).status_code == 202
    token = link_token(outbox[-1])
    view = client.get(f"/api/v1/registration-alerts/{token}").json()
    assert "heart_key" not in view                      # opening the link (a mail scanner) issues nothing
    confirmed = client.post(f"/api/v1/registration-alerts/{token}/confirm").json()
    assert confirmed["status"] == "on" and confirmed["heart_key"]
    return confirmed["heart_key"]


def test_one_confirm_then_one_tap_per_camp(client: TestClient, db: FakeSupabase, outbox: list) -> None:
    key = first_heart(client, outbox)
    sent = len(outbox)
    res = client.put(f"/api/v1/hearts/{OTHER_CAMP}", headers={"X-Heart-Key": key})
    assert res.status_code == 200 and res.json() == {"camp_id": OTHER_CAMP, "hearted": True}
    assert len(outbox) == sent                          # no second confirm email
    listed = client.get("/api/v1/hearts", headers={"X-Heart-Key": key}).json()
    assert {c["camp_id"] for c in listed["camps"]} == {CAMP, OTHER_CAMP}
    assert listed["email_hint"].startswith("m") and "mom@" not in listed["email_hint"]
    rows = [r for r in db.tables["registration_alerts"] if r["camp_id"] == OTHER_CAMP]
    assert len(rows) == 1 and rows[0]["confirmed_at"] and rows[0]["email"] == "mom@example.com"
    # Hearting again changes nothing.
    client.put(f"/api/v1/hearts/{OTHER_CAMP}", headers={"X-Heart-Key": key})
    assert len([r for r in db.tables["registration_alerts"] if r["camp_id"] == OTHER_CAMP]) == 1


def test_a_heart_gets_the_date_when_it_is_posted(client: TestClient, db: FakeSupabase, outbox: list) -> None:
    key = first_heart(client, outbox)
    client.put(f"/api/v1/hearts/{OTHER_CAMP}", headers={"X-Heart-Key": key})
    assert run(local(0, 9))["addresses_emailed"] == 0                # no checked date yet: nothing to say
    open_window(db, local(20, 10), camp_id=OTHER_CAMP)  # the camp posts it and we check it
    result = run(local(0, 9))
    assert result["addresses_emailed"] == 1 and "mom@example.com" == outbox[-1].to
    listed = client.get("/api/v1/hearts", headers={"X-Heart-Key": key}).json()["camps"]
    assert next(c for c in listed if c["camp_id"] == OTHER_CAMP)["opens_at"]


def test_unheart_stops_the_emails(client: TestClient, db: FakeSupabase, outbox: list) -> None:
    key = first_heart(client, outbox)
    res = client.delete(f"/api/v1/hearts/{CAMP}", headers={"X-Heart-Key": key})
    assert res.json() == {"camp_id": CAMP, "hearted": False}
    assert client.get("/api/v1/hearts", headers={"X-Heart-Key": key}).json()["camps"] == []
    open_window(db, local(20, 10))
    assert run(local(0, 9))["addresses_emailed"] == 0
    client.put(f"/api/v1/hearts/{CAMP}", headers={"X-Heart-Key": key})   # and back on, still no email
    assert len(client.get("/api/v1/hearts", headers={"X-Heart-Key": key}).json()["camps"]) == 1


def test_no_key_or_a_wrong_key_is_refused(client: TestClient, db: FakeSupabase, outbox: list) -> None:
    first_heart(client, outbox)
    assert client.put(f"/api/v1/hearts/{OTHER_CAMP}").status_code == 401
    assert client.put(f"/api/v1/hearts/{OTHER_CAMP}", headers={"X-Heart-Key": "guess"}).status_code == 401
    assert client.get("/api/v1/hearts", headers={"X-Heart-Key": "x" * 500}).status_code == 401
    # Only the hash is stored.
    assert all("key_hash" in r and len(r["key_hash"]) == 64 for r in db.tables["heart_keys"])


def test_unpublished_camp_cannot_be_hearted(client: TestClient, db: FakeSupabase, outbox: list) -> None:
    key = first_heart(client, outbox)
    db.table("camps").update({"is_active": False}).eq("id", OTHER_CAMP).execute()
    assert client.put(f"/api/v1/hearts/{OTHER_CAMP}", headers={"X-Heart-Key": key}).status_code == 404

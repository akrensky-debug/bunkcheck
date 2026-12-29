"""Deleting a family deletes the owner's sign-in account and her registration alerts too
(docs/legal/retention.md), unless she still belongs to another household."""

from __future__ import annotations

import logging

from tests.conftest import CAMP, DAD, GRANDMA, OWNER, h, invite, join


def alerts(db, *rows: tuple[str, str]) -> None:
    db.table("registration_alerts").insert([
        {"camp_id": CAMP, "email": email, "token": token, "confirmed_at": "2026-10-01T00:00:00+00:00"}
        for email, token in rows]).execute()


def emails_with_alerts(db) -> set[str]:
    return {a["email"] for a in db.tables.get("registration_alerts", [])}


def test_delete_everything_takes_the_account_and_alerts(client, db, family):
    fid = family["id"]
    join(client, invite(client, fid, "Dad", "dad@example.com", "co_parent"), DAD)
    alerts(db, ("mom@example.com", "a1"), ("dad@example.com", "a2"), ("neighbour@example.com", "a3"))
    db.table("registration_alert_sends").insert({
        "alert_id": db.tables["registration_alerts"][0]["id"], "kind": "open_now",
        "opens_at": "2027-02-01T14:00:00+00:00"}).execute()

    assert client.delete(f"/api/v1/families/{fid}", headers=h(OWNER)).status_code == 204

    assert db.auth.deleted == [OWNER]
    assert client.get("/api/v1/me/families", headers=h(OWNER)).status_code == 401   # she can't sign in
    assert emails_with_alerts(db) == {"dad@example.com", "neighbour@example.com"}
    assert db.tables["registration_alert_sends"] == []
    assert not [r for t in ("families", "family_members", "family_events") for r in db.tables.get(t, [])]
    # Dad's account is his own: it stays, without this family.
    assert client.get("/api/v1/me/families", headers=h(DAD)).json() == []


def test_alerts_under_a_different_case_still_go(client, db, family):
    alerts(db, ("mom@example.com", "a1"))
    db.auth.emails[OWNER] = "Mom@Example.com"
    client.delete(f"/api/v1/families/{family['id']}", headers=h(OWNER))
    assert emails_with_alerts(db) == set()


def test_heart_keys_on_the_account_email_go_with_the_alerts(client, db, family):
    """A surviving key could add new confirmed alerts for an address that asked to be deleted."""
    db.table("heart_keys").insert([{"email": "mom@example.com", "key_hash": "k1"},
                                   {"email": "neighbour@example.com", "key_hash": "k2"}]).execute()
    assert client.delete(f"/api/v1/families/{family['id']}", headers=h(OWNER)).status_code == 204
    assert [k["email"] for k in db.tables["heart_keys"]] == ["neighbour@example.com"]


def test_an_owner_who_is_in_another_household_keeps_her_account(client, db, family):
    """Deleting the account would also remove her from grandma's household."""
    gma = client.post("/api/v1/families").json()
    client.post(f"/api/v1/families/{gma['id']}/claim", headers=h(GRANDMA))
    res = client.post(f"/api/v1/families/{gma['id']}/members/invite", headers=h(GRANDMA),
                      json={"display_name": "Mom", "email": "mom@example.com", "role": "co_parent"})
    join(client, res.json(), OWNER)
    alerts(db, ("mom@example.com", "a1"))

    assert client.delete(f"/api/v1/families/{family['id']}", headers=h(OWNER)).status_code == 204

    assert db.auth.deleted == []
    assert emails_with_alerts(db) == {"mom@example.com"}
    assert [f["family_id"] for f in client.get("/api/v1/me/families", headers=h(OWNER)).json()] == [gma["id"]]
    assert [f["id"] for f in db.tables["families"]] == [gma["id"]]


def test_a_guest_family_deletes_alone(client, db):
    fam = client.post("/api/v1/families").json()
    alerts(db, ("mom@example.com", "a1"))
    assert client.delete(f"/api/v1/families/{fam['id']}").status_code == 204
    assert db.tables["families"] == [] and db.auth.deleted == []
    assert emails_with_alerts(db) == {"mom@example.com"}


def test_only_the_owner_can_delete(client, db, family):
    join(client, invite(client, family["id"], "Dad", "dad@example.com", "co_parent"), DAD)
    assert client.delete(f"/api/v1/families/{family['id']}", headers=h(DAD)).status_code == 403
    assert db.auth.deleted == [] and len(db.tables["families"]) == 1


def test_a_failed_account_delete_still_deletes_the_family_and_says_so(client, db, family, monkeypatch, caplog):
    def refuse(_uid):
        raise RuntimeError("auth is down")
    monkeypatch.setattr(type(db.auth), "admin", property(lambda self: type("A", (), {
        "delete_user": staticmethod(refuse),
        "get_user_by_id": staticmethod(lambda uid: type("R", (), {"user": type("U", (), {"email": "mom@example.com"})})),
    })))
    with caplog.at_level(logging.ERROR, logger="campfinder.kit.service"):
        assert client.delete(f"/api/v1/families/{family['id']}", headers=h(OWNER)).status_code == 204
    assert db.tables["families"] == []
    assert OWNER in caplog.text and "mom@example.com" not in caplog.text   # the id to act on, never the email

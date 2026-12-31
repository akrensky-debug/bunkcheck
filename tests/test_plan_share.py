"""The friend link: which camp, which week, and nothing else about the family."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from tests.conftest import DAD, GRANDMA, OWNER, STRANGER, h, invite, join
from tests.test_summer_board import ART, KENT, KENT_W3, pick, seed


def share(client, fid, **body):
    res = client.post(f"/api/v1/families/{fid}/plan-share", headers=h(OWNER), json=body)
    assert res.status_code == 201, res.text
    return res.json()["url"].rsplit("/", 1)[1]


def opened(client, token):
    return client.get(f"/api/v1/plans/{token}")


def test_a_friend_sees_camps_and_weeks_only(client, db, family):
    fid = family["id"]
    seed(db, fid)
    profile = db.tables["families"][0]["profile"]
    profile["kids"][0]["notes"] = "peanut allergy"
    profile["away"] = [{"start_date": "2027-07-12", "end_date": "2027-07-16", "label": "Lake house"}]
    pick(client, fid, week_of="2027-07-19", camp_id=KENT, session_id=KENT_W3, state="chosen", note="ask about the bus")
    pick(client, fid, week_of="2027-07-05", camp_id=ART)                 # only an idea

    res = opened(client, share(client, fid))
    assert res.status_code == 200 and res.headers["cache-control"] == "private, no-store"
    kid, = res.json()["kids"]
    assert kid["label"] == "Kid 1"
    camp, = kid["camps"]
    assert (camp["name"], camp["start_date"], camp["end_date"], camp["status"]) == (
        "Kent County Y", "2027-07-19", "2027-07-23", "picked")
    for private in ("Maya", "peanut", "Lake house", "bus", "Sunny Art", "Providence", "325", "310", fid):
        assert private not in res.text, private


def test_names_never_show_even_on_a_link_made_when_they_could(client, db, family):
    fid = family["id"]
    seed(db, fid)
    token = share(client, fid, show_names=True)              # a page loaded before the change still sends it
    db.tables["plan_shares"][0]["show_names"] = True         # and links made with the box ticked are still live
    res = opened(client, token)
    assert res.json()["kids"][0]["label"] == "Kid 1" and "Maya" not in res.text


def test_registered_beats_picked_for_the_same_camp(client, db, family):
    fid = family["id"]
    seed(db, fid)
    pick(client, fid, week_of="2027-07-19", camp_id=KENT, session_id=KENT_W3, state="chosen")
    db.table("family_registrations").insert(
        {"family_id": fid, "camp_id": KENT, "session_id": KENT_W3, "child_name": "Maya", "status": "registered"}).execute()
    camps = opened(client, share(client, fid)).json()["kids"][0]["camps"]
    assert [(c["status"], c["city"]) for c in camps] == [("registered", "Warwick")]


def test_a_registration_with_no_child_is_left_out_when_there_are_two_kids(client, db, family):
    fid = family["id"]
    seed(db, fid)
    db.tables["families"][0]["profile"]["kids"].append({"name": "Leo", "age": 10})
    db.table("family_registrations").insert(
        {"family_id": fid, "camp_id": KENT, "session_id": KENT_W3, "status": "registered"}).execute()
    assert [k["camps"] for k in opened(client, share(client, fid)).json()["kids"]] == [[], []]


def test_one_live_link_that_can_be_turned_off(client, db, family):
    fid = family["id"]
    seed(db, fid)
    first, second = share(client, fid), share(client, fid)
    assert opened(client, first).status_code == 404 and opened(client, second).status_code == 200
    mine = client.get(f"/api/v1/families/{fid}/plan-share", headers=h(OWNER)).json()
    assert mine["open_count"] == 1 and "token" not in str(mine) and "url" not in mine
    assert client.delete(f"/api/v1/families/{fid}/plan-share", headers=h(OWNER)).status_code == 204
    gone, unknown = opened(client, second), opened(client, "nope")
    assert gone.status_code == unknown.status_code == 404 and gone.json() == unknown.json()
    assert client.get(f"/api/v1/families/{fid}/plan-share", headers=h(OWNER)).json() is None

    third = share(client, fid)
    db.tables["plan_shares"][-1]["expires_at"] = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    assert opened(client, third).status_code == 404
    actions = [a["action"] for a in db.tables["family_audit_log"]]
    assert actions.count("plan_shared") == 3 and actions.count("plan_share_withdrawn") == 1


def test_only_the_owner_and_co_parents_can_share(client, db, family):
    fid = family["id"]
    seed(db, fid)
    join(client, invite(client, fid, "Dan", "dad@example.com", "co_parent"), DAD)
    join(client, invite(client, fid, "Grandma", "grandma@example.com", "caregiver"), GRANDMA)
    url = f"/api/v1/families/{fid}/plan-share"
    assert client.post(url, json={}, headers=h(DAD)).status_code == 201
    for call in (client.get, client.post, client.delete):
        extra = {"json": {}} if call == client.post else {}
        assert call(url, headers=h(GRANDMA), **extra).status_code == 403
        assert call(url, headers=h(STRANGER), **extra).status_code == 403
        assert call(url, **extra).status_code == 401
    guest = client.post("/api/v1/families").json()["id"]               # not saved to an account yet
    assert client.post(f"/api/v1/families/{guest}/plan-share", json={}, headers=h(OWNER)).status_code == 403


def test_the_export_has_the_link_but_not_its_key(client, db, family):
    fid = family["id"]
    seed(db, fid)
    share(client, fid)
    res = client.get(f"/api/v1/families/{fid}/export", headers=h(OWNER))
    assert len(res.json()["summer_plan_links"]) == 1
    assert db.tables["plan_shares"][0]["token_hash"] not in res.text

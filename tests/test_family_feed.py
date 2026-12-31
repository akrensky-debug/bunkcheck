"""Trips on the planner, and what a calendar link shows (services/family_feed.py)."""

from __future__ import annotations

from tests.conftest import GRANDMA, OWNER, h, invite, join
from tests.test_summer_board import ART, ART_W1, KENT, KENT_W3, board, cell, pick, seed

TRIP = {"label": "Cape Cod", "start_date": "2027-07-12", "end_date": "2027-07-16"}


def save(client, fid, trips):
    return client.patch(f"/api/v1/families/{fid}/brief", headers=h(OWNER), json={"away": trips})


def feed(client, url):
    return client.get(url.replace("http://testserver", "")).text.replace("\r\n ", "")


def test_a_trip_marks_the_week_and_removing_it_opens_it_again(client, db, family):
    fid = family["id"]
    seed(db, fid)
    assert save(client, fid, [TRIP]).status_code == 200
    away = cell(board(client, fid), "2027-07-12")
    assert (away["state"], away["label"]) == ("away", "Cape Cod")
    save(client, fid, [])
    assert cell(board(client, fid), "2027-07-12")["state"] == "open"


def test_trips_are_checked_on_the_way_in(client, db, family):
    fid = family["id"]
    seed(db, fid)
    assert save(client, fid, [{**TRIP, "end_date": "2027-07-01"}]).status_code == 422
    assert save(client, fid, [TRIP] * 41).status_code == 422
    save(client, fid, [{**TRIP, "label": "   "}])
    assert cell(board(client, fid), "2027-07-12")["label"] == "Away"


def test_a_parents_calendar_has_trips_and_picked_camps(client, db, family):
    fid = family["id"]
    seed(db, fid)
    save(client, fid, [TRIP, {**TRIP, "label": "Grandma's", "child_name": "Maya", "start_date": "2027-08-02", "end_date": "2027-08-06"}])
    pick(client, fid, week_of="2027-07-19", camp_id=KENT, session_id=KENT_W3, state="chosen")
    pick(client, fid, week_of="2027-07-05", camp_id=ART, session_id=ART_W1, state="idea")
    fam = client.get("/api/v1/me/family", headers=h(OWNER)).json()
    for url in {fam["calendar_url"], fam["my_calendar_url"]}:
        ics = feed(client, url)
        assert "SUMMARY:Cape Cod" in ics and "DTSTART;VALUE=DATE:20270712" in ics
        assert "DTEND;VALUE=DATE:20270717" in ics                       # the day after the last day
        assert "SUMMARY:Maya: Grandma's" in ics
        assert "SUMMARY:Maya: Kent County Y (picked\\, not booked)" in ics
        assert "Sunny Art" not in ics                                    # still an idea
        assert feed(client, url).count("UID:trip-") == 2


def test_a_booked_camp_shows_once(client, db, family):
    fid = family["id"]
    seed(db, fid)
    pick(client, fid, week_of="2027-07-19", camp_id=KENT, session_id=KENT_W3, state="chosen")
    db.table("family_events").insert({"family_id": fid, "title": "Maya: Kent County Y", "child_name": "Maya", "camp_id": KENT,
                                      "session_id": KENT_W3, "start_date": "2027-07-19", "end_date": "2027-07-23"}).execute()
    ics = feed(client, client.get("/api/v1/me/family", headers=h(OWNER)).json()["calendar_url"])
    assert ics.count("Kent County Y") == 1 and "not booked" not in ics


def test_a_caregivers_calendar_never_says_the_house_is_empty(client, db, family):
    fid = family["id"]
    seed(db, fid)
    save(client, fid, [TRIP])
    pick(client, fid, week_of="2027-07-19", camp_id=KENT, session_id=KENT_W3, state="chosen")
    for role in ("caregiver", "viewer"):
        db.table("family_members").delete().eq("email", "grandma@example.com").execute()
        join(client, invite(client, fid, "Grandma", "grandma@example.com", role), GRANDMA)
        ics = feed(client, client.get("/api/v1/me/family", headers=h(GRANDMA)).json()["my_calendar_url"])
        assert "BEGIN:VCALENDAR" in ics and "Cape Cod" not in ics and "Kent County Y" not in ics


def test_a_trip_can_come_before_any_other_answer(client, db):
    """The planner takes a vacation from a new guest who hasn't named a kid or a school yet."""
    fam = client.post("/api/v1/families").json()
    res = client.patch(f"/api/v1/families/{fam['id']}/brief", json={"away": [TRIP]})
    assert res.status_code == 200 and res.json()["next_question"]["field"] == "kids"
    assert "SUMMARY:Cape Cod" in feed(client, fam["calendar_url"])

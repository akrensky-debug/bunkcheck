"""Sending owner emails in a batch through the API (owners/batch.py, POST /internal/owners/outreach):
its own secret, a preview that sends nothing, and a send limited to the camps named."""

from __future__ import annotations

import pytest

from campfinder import mailer
from tests.test_owner_confirmation import CAMP_ID, camp  # noqa: F401
from tests.test_owner_outreach import checked, many_ready  # noqa: F401

SECRET = "outreach-test-secret"
URL = "/api/v1/internal/owners/outreach"


@pytest.fixture(autouse=True)
def outreach_secret(monkeypatch):
    monkeypatch.setenv("OWNER_OUTREACH_SECRET", SECRET)


def call(client, secret=SECRET, **body):
    headers = {"X-Outreach-Secret": secret} if secret else {}
    return client.post(URL, headers=headers, json={"by": "Claude for Andrew", **body})


def test_wrong_or_missing_secret_is_refused(client, checked, outbox, monkeypatch):  # noqa: F811
    assert call(client, secret=None).status_code == 401
    assert call(client, secret="nope", send=True, camp_ids=[CAMP_ID]).status_code == 401
    monkeypatch.delenv("OWNER_OUTREACH_SECRET")
    assert call(client).status_code == 401          # off when the server has no secret
    assert outbox == []


def test_the_cron_secret_does_not_open_it(client, checked, monkeypatch):  # noqa: F811
    monkeypatch.setenv("BOOKING_CRON_SECRET", "cron-secret")
    assert call(client, secret="cron-secret").status_code == 401


def test_preview_lists_who_is_ready_and_sends_nothing(client, checked, db, outbox):  # noqa: F811
    db.table("camps").insert({"id": "66666666-0000-0000-0000-000000000001", "name": "Unchecked Camp",
                              "city": "Providence", "state": "RI", "zip": "02906", "camp_type": "day",
                              "is_active": True, "email": "a@b.example", "verification_status": "unverified"}).execute()
    res = call(client)
    assert res.status_code == 200
    body = res.json()
    assert [r["camp_id"] for r in body["ready"]] == [CAMP_ID]
    assert body["ready"][0]["email"] == "info@riverside.example"
    assert body["not_ready"] == {"not checked by a person yet": 1}
    assert body["email_on"] is True and body["daily_cap"] == 20
    assert outbox == [] and not db.tables.get("listing_confirmations")


def test_send_goes_to_the_camps_named_and_returns_no_links(client, checked, db, outbox):  # noqa: F811
    res = call(client, send=True, camp_ids=[CAMP_ID])
    assert res.status_code == 200
    body = res.json()
    assert [s["camp_id"] for s in body["sent"]] == [CAMP_ID] and body["stopped"] is None
    assert len(outbox) == 1 and outbox[0].to == "info@riverside.example"
    assert "/owners/confirm/" not in res.text                 # the owner's link stays the owner's
    assert db.tables["listing_confirmations"][0]["sent_by"] == "Claude for Andrew"
    assert body["sent_in_last_24h"] == 1


def test_send_is_all_or_nothing_when_a_named_camp_is_not_ready(client, checked, outbox):  # noqa: F811
    res = call(client, send=True, camp_ids=[CAMP_ID, "77777777-0000-0000-0000-000000000000"])
    assert res.status_code == 409 and "Nothing sent" in res.json()["detail"]
    assert outbox == []


def test_send_refuses_when_email_is_off(client, checked, db, outbox):  # noqa: F811
    mailer.set_mailer(mailer.LogMailer())
    res = call(client, send=True, camp_ids=[CAMP_ID])
    assert res.status_code == 503 and "EMAIL_MODE" in res.json()["detail"]
    assert not db.tables.get("listing_confirmations")        # nothing recorded as sent either
    assert call(client).json()["email_on"] is False


def test_send_needs_camps_and_no_repeats(client, checked):  # noqa: F811
    assert call(client, send=True).status_code == 422
    assert call(client, send=True, camp_ids=[CAMP_ID, CAMP_ID]).status_code == 422
    assert call(client, send=True, camp_ids=[f"x{i}" for i in range(21)]).status_code == 422


def test_the_daily_cap_stops_a_batch_part_way(client, db, outbox, monkeypatch):
    monkeypatch.setenv("OWNER_OUTREACH_DAILY_CAP", "2")
    ids = many_ready(db, 3)
    res = call(client, send=True, camp_ids=ids)
    body = res.json()
    assert res.status_code == 200 and len(body["sent"]) == 2 and len(outbox) == 2
    assert body["not_sent"] == [ids[2]] and "Stopped at Camp 2" in body["stopped"]

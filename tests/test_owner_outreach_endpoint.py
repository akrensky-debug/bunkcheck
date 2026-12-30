"""Sending owner emails in a batch through the API (owners/batch.py, POST /internal/owners/outreach):
its own secret, a preview that sends
nothing, and a send that takes the one-time code Andrew gets for that exact batch."""

from __future__ import annotations

import hashlib
import re
from datetime import timedelta

import pytest

from campfinder import mailer
from tests import clock
from tests.test_owner_confirmation import CAMP_ID, camp  # noqa: F401
from tests.test_owner_outreach import checked, many_ready  # noqa: F401

SECRET = "outreach-test-secret"
ANDREW = "andrew@example.com"
URL = "/api/v1/internal/owners/outreach"


@pytest.fixture(autouse=True)
def outreach_secret(monkeypatch):
    monkeypatch.setenv("OWNER_OUTREACH_SECRET", SECRET)
    monkeypatch.setenv("OWNER_FORWARD_TO", ANDREW)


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


def ask(client, outbox, ids=(CAMP_ID,), **body) -> str:
    """Ask to send, then read the code out of Andrew's email, as he would."""
    res = call(client, send=True, camp_ids=list(ids), **body)
    assert res.status_code == 200, res.text
    assert outbox[-1].to == ANDREW
    code = re.search(r"Code: ([A-Z0-9]{4}-[A-Z0-9]{4})", outbox[-1].text).group(1)
    assert code not in res.text and code.replace("-", "") not in res.text      # the caller never sees it
    return code


def to_camps(outbox) -> list[str]:
    return [m.to for m in outbox if m.to != ANDREW]


def test_the_key_alone_only_asks_andrew(client, checked, db, outbox):  # noqa: F811
    res = call(client, send=True, camp_ids=[CAMP_ID])
    assert res.status_code == 200 and res.json()["needs_code"] is True and res.json()["sent"] == []
    assert [m.to for m in outbox] == [ANDREW] and not db.tables.get("listing_confirmations")
    text = outbox[0].text
    assert "Claude for Andrew wants to send the listing email to 1 camp" in text
    assert "info@riverside.example" in text and "Is it right? One click tells us" in text   # who, and what it says
    assert "[their link]" in text                                                            # but no working link


def test_the_code_sends_once_to_the_camps_named_and_returns_no_links(client, checked, db, outbox):  # noqa: F811
    code = ask(client, outbox)
    res = call(client, send=True, camp_ids=[CAMP_ID], code=code.lower().replace("-", " "))   # typed loosely
    assert res.status_code == 200
    body = res.json()
    assert [s["camp_id"] for s in body["sent"]] == [CAMP_ID] and body["stopped"] is None
    assert to_camps(outbox) == ["info@riverside.example"]
    assert "/owners/confirm/" not in res.text                 # the owner's link stays the owner's
    assert db.tables["listing_confirmations"][0]["sent_by"] == "Claude for Andrew (approved by code)"
    assert body["sent_in_last_24h"] == 1
    db.table("listing_confirmations").update({"status": "superseded"}).eq("camp_id", CAMP_ID).execute()  # ready again
    again = call(client, send=True, camp_ids=[CAMP_ID], code=code)
    assert again.status_code == 403 and len(to_camps(outbox)) == 1


def test_a_wrong_code_sends_nothing_and_five_end_it(client, checked, outbox):  # noqa: F811
    code = ask(client, outbox)
    for _ in range(5):
        assert call(client, send=True, camp_ids=[CAMP_ID], code="AAAA-AAAA").status_code == 403
    res = call(client, send=True, camp_ids=[CAMP_ID], code=code)
    assert res.status_code == 403 and "too many wrong codes" in res.json()["detail"]
    assert to_camps(outbox) == []


def test_a_code_is_for_one_list_of_camps_and_one_kind_of_email(client, db, outbox):
    ids = many_ready(db, 3)
    code = ask(client, outbox, ids[:2])
    for body in ({"camp_ids": ids}, {"camp_ids": ids[:1]}, {"camp_ids": ids[:2], "update": True}):
        assert call(client, send=True, code=code, **body).status_code == 403
    assert to_camps(outbox) == []
    assert len(call(client, send=True, camp_ids=ids[1::-1], code=code).json()["sent"]) == 2   # any order


def test_a_listing_that_changed_after_he_was_asked_needs_a_new_code(client, checked, db, outbox):  # noqa: F811
    code = ask(client, outbox)
    db.table("sessions").update({"price": 999.0}).eq("camp_id", CAMP_ID).execute()
    res = call(client, send=True, camp_ids=[CAMP_ID], code=code)
    assert res.status_code == 409 and "changed after Andrew was asked" in res.json()["detail"]
    assert to_camps(outbox) == []


def test_a_code_expires_and_a_newer_one_replaces_it(client, checked, outbox):  # noqa: F811
    first, second = ask(client, outbox), ask(client, outbox)
    assert call(client, send=True, camp_ids=[CAMP_ID], code=first).status_code == 403
    clock.set_today(clock.FROZEN + timedelta(hours=25))
    assert call(client, send=True, camp_ids=[CAMP_ID], code=second).status_code == 403
    assert to_camps(outbox) == []


def test_the_stored_row_never_holds_the_code(client, checked, db, outbox):  # noqa: F811
    code = ask(client, outbox)
    row = str(db.tables["outreach_approvals"])
    assert code not in row and code.replace("-", "") not in row
    assert hashlib.sha256(code.replace("-", "").encode()).hexdigest() not in row   # keyed, not a plain hash


def test_no_address_for_the_code_or_too_many_asks_sends_nothing(client, checked, outbox, monkeypatch):  # noqa: F811
    for _ in range(5):
        ask(client, outbox)
    assert call(client, send=True, camp_ids=[CAMP_ID]).status_code == 429
    monkeypatch.delenv("OWNER_FORWARD_TO")
    assert call(client, send=True, camp_ids=[CAMP_ID]).status_code == 503
    assert to_camps(outbox) == []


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


def test_the_daily_cap_is_checked_before_asking_and_again_while_sending(client, db, outbox, monkeypatch):
    monkeypatch.setenv("OWNER_OUTREACH_DAILY_CAP", "2")
    ids = many_ready(db, 3)
    res = call(client, send=True, camp_ids=ids)
    assert res.status_code == 409 and "only 2 left" in res.json()["detail"] and outbox == []
    monkeypatch.setenv("OWNER_OUTREACH_DAILY_CAP", "3")
    code = ask(client, outbox, ids)
    monkeypatch.setenv("OWNER_OUTREACH_DAILY_CAP", "2")       # lowered after he said yes
    body = call(client, send=True, camp_ids=ids, code=code).json()
    assert len(body["sent"]) == 2 and len(to_camps(outbox)) == 2
    assert body["not_sent"] == [ids[2]] and "Stopped at Camp 2" in body["stopped"]

"""
Sending a batch of listing (or season update) emails from the API, so a session can do it
without a shell on the server. POST /api/v1/internal/owners/outreach (routers/owners.py).

Three steps, on purpose:

  preview(...)   who is ready right now, in order, and why the rest aren't. Sends nothing.
  send(...)      without a code: checks the camps named and emails Andrew the list and a
                 one-time code (owners/approval.py). Sends nothing to a camp.
  send(code=)    the camps named, by id, taken from a preview. Every one must still be ready;
                 if any isn't, nothing is sent. Then each goes through the same send as
                 `python -m campfinder.owners send`: the hand check, the do-not-contact list,
                 the daily cap and the postal address all still apply, and it stops at the
                 first email that can't go out.

Nothing returned carries an owner's confirmation link: those are the owner's to use, and a
caller has no need to see them.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from campfinder.mailer import LogMailer, OffMailer, get_mailer
from campfinder.owners import approval, outreach, season, service

MAX_PER_CALL = 20


class BatchError(Exception):
    """The request can't be done as asked. status follows HTTP."""

    def __init__(self, detail: str, status: int = 409):
        super().__init__(detail)
        self.detail, self.status = detail, status


def _queue(update: bool) -> service.Queue:
    return season.queue() if update else service.queue()


def _row(camp: dict[str, Any], email: str) -> dict[str, Any]:
    return {"camp_id": str(camp["id"]), "name": camp["name"], "city": camp.get("city"),
            "state": camp.get("state"), "email": email}


def email_on() -> bool:
    """False when EMAIL_MODE is log or off (or Resend has no key). The one-at-a-time send then
    records the email as sent but only notes "not emailed"; a batch refuses instead."""
    return not isinstance(get_mailer(), (LogMailer, OffMailer))


def _allowance() -> dict[str, Any]:
    return {"email_on": email_on(), "sent_in_last_24h": outreach.sent_in_window(), "daily_cap": outreach.daily_cap()}


def preview(update: bool = False, limit: int = 10) -> dict[str, Any]:
    q = _queue(update)
    return {
        "email": "season update" if update else "listing",
        "ready": [_row(c, e) for c, e in q.ready[: max(0, min(limit, MAX_PER_CALL))]],
        "ready_total": len(q.ready),
        "not_ready": dict(Counter(why for _, why in q.waiting).most_common()),   # how many, by reason
        **_allowance(),
    }


async def send(camp_ids: list[str], by: str, update: bool = False, code: str | None = None) -> dict[str, Any]:
    ids = [str(i) for i in camp_ids]
    if not ids:
        raise BatchError("Name the camps to send to, by id, from a preview.", 422)
    if len(ids) > MAX_PER_CALL:
        raise BatchError(f"At most {MAX_PER_CALL} camps a call.", 422)
    if len(set(ids)) != len(ids):
        raise BatchError("A camp is named twice.", 422)
    if not email_on():
        raise BatchError("Nothing sent: email is off on this server (EMAIL_MODE isn't resend, or Resend "
                         "has no key). Turn it on, then send again.", 503)
    ready = {str(c["id"]): (c, e) for c, e in _queue(update).ready}
    not_ready = [i for i in ids if i not in ready]
    if not_ready:
        raise BatchError(f"Nothing sent: not ready now: {', '.join(not_ready)}. Preview again.")

    kind = "season_update" if update else "listing"
    try:
        prepared = [(season if update else service).prepare(ready[i][0]) for i in ids]
        if not code:
            left = outreach.daily_cap() - outreach.sent_in_window()
            if len(ids) > left:
                raise BatchError(f"Nothing sent: {len(ids)} camps, but only {max(0, left)} left under today's cap.")
            expires = await approval.ask(kind, prepared, by)
            return {"needs_code": True, "asked": "Andrew, by email", "code_expires": expires.isoformat(),
                    "camps": [_row(p.camp, p.email.to) for p in prepared], "sent": [], **_allowance()}
        approval.use(code, kind, prepared)
    except approval.ApprovalError as e:
        raise BatchError(e.detail, e.status) from e
    except service.ConfirmationError as e:
        raise BatchError(f"Nothing sent: {e}") from e

    do_send = season.send if update else service.send
    sent: list[dict[str, Any]] = []
    stopped = None
    for cid in ids:
        camp, _ = ready[cid]
        try:
            done = await do_send(camp, sent_by=f"{by} (approved by code)")
        except service.ConfirmationError as e:   # today's cap, the do-not-contact list, no postal address
            stopped = f"Stopped at {camp['name']}: {e}"
            break
        sent.append(_row(camp, done.email.to))
    return {"sent": sent, "stopped": stopped, "not_sent": [i for i in ids if i not in {s["camp_id"] for s in sent}],
            **_allowance()}

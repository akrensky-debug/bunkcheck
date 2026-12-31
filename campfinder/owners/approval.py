"""
Andrew's say-so for a batch of camp emails: a one-time code, emailed to OWNER_FORWARD_TO.

On 30 December 2026 a session emailed nine camps before Andrew had seen the final list. The key it
used is shared by every session in the environment, so a key can't show that he agreed. A code sent
to his inbox can.

The code is good for one batch: these camps, these exact emails, once, for 24 hours, five tries. If a
listing, an address or the wording changes in between, the code stops working and he is asked again.
Only a hash keyed with OWNER_OUTREACH_SECRET is stored, so reading the table doesn't reveal it.

What it doesn't stop: someone who can read that inbox, or run commands on the server
(`python -m campfinder.owners send` needs no code).
"""

from __future__ import annotations

import hashlib
import hmac
import html
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from campfinder.database import get_supabase
from campfinder.emails import layout
from campfinder.mailer import Email, get_mailer

TTL = timedelta(hours=24)
MAX_TRIES = 5
ASKS_PER_HOUR = 5
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # no 0/O, 1/I/L
CODE_LENGTH = 8


class ApprovalError(Exception):
    """No code could be sent, or the one given isn't good for this batch. status follows HTTP."""

    def __init__(self, detail: str, status: int = 403):
        super().__init__(detail)
        self.detail, self.status = detail, status


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ts(value: Any) -> datetime:
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _hash(approval_id: str, code: str) -> str:
    plain = "".join(ch for ch in code.upper() if ch.isalnum())
    key = os.environ.get("OWNER_OUTREACH_SECRET", "").encode()
    return hmac.new(key, f"{approval_id}:{plain}".encode(), hashlib.sha256).hexdigest()


def emails_hash(prepared: list[Any]) -> str:
    """What he approves: who each email goes to and what it says. Each email's link is new every
    time it's built, so it's left out."""
    h = hashlib.sha256()
    for p in sorted(prepared, key=lambda p: str(p.camp["id"])):
        for part in (str(p.camp["id"]), p.email.to, p.email.subject, p.email.text.replace(p.token, "")):
            h.update(part.encode() + b"\0")
    return h.hexdigest()


def _shown_html(text: str) -> str:
    """The sample email's words, with each address as a label. The owner's own link stays dead."""
    out = []
    for part in re.split(r"(https?://\S+)", text):
        if not part.startswith(("http://", "https://")):
            out.append(html.escape(part).replace("\n", "<br>"))
        elif "[their" in part:
            out.append("<em>their confirm link</em>")
        else:
            out.append(layout.link(layout.short_url(part), part))
    return "".join(out).replace("</em> link]", "</em>")


def _email(to: str, code: str, kind: str, prepared: list[Any], by: str) -> Email:
    n = len(prepared)
    what = "season update" if kind == "season_update" else "listing"
    lead = f"{by} wants to send the {what} email to {n} camp{'s' if n != 1 else ''}. Nothing has gone out."
    ask = "If you agree, give the code to the session that asked you. If you didn't expect this, do nothing."
    good_for = "It works once, for these camps and this wording, for 24 hours."
    who = [(p.camp["name"], p.email.to) for p in prepared]
    sample = prepared[0]
    shown = sample.email.text.replace(sample.token, "[their link]")
    text = "\n".join([lead, "", f"Code: {code}", "", ask, good_for, "", "Who gets it:",
                      *[f"  {name}: {addr}" for name, addr in who], "",
                      f"What {sample.camp['name']} would get:", "", f"Subject: {sample.email.subject}", "", shown])
    e = html.escape
    body = (f"<p>{e(lead)}</p>"
            + layout.box(f"Code: <strong>{code}</strong>")
            + f"<p>{e(ask)} {e(good_for)}</p><p><strong>Who gets it</strong></p>"
            + layout.box("<br>".join(f"{e(name)}: {e(addr)}" for name, addr in who))
            + f"<p><strong>What {e(sample.camp['name'])} would get</strong></p>"
            + layout.box(f"Subject: {e(sample.email.subject)}<br><br>" + _shown_html(shown)))
    return Email(to=to, subject=f"Your code to email {n} camp{'s' if n != 1 else ''}", text=text,
                 html=layout.wrap(body, preheader=lead,
                                  why="You get this because this address approves emails to camps for Bunkcheck."),
                 from_name=layout.BUNKCHECK)


async def ask(kind: str, prepared: list[Any], by: str) -> datetime:
    """Email Andrew the list, one full email and a new code. Returns when the code expires. Any
    earlier unused code stops working, so only the newest email in his inbox counts."""
    to = os.environ.get("OWNER_FORWARD_TO", "").strip()
    if not to:
        raise ApprovalError("Nothing sent: there's nowhere to send the approval code (OWNER_FORWARD_TO isn't set).", 503)
    sb, now = get_supabase(), _now()
    asked = sb.table("outreach_approvals").select("id") \
        .gte("created_at", (now - timedelta(hours=1)).isoformat()).execute().data or []
    if len(asked) >= ASKS_PER_HOUR:
        raise ApprovalError("Nothing sent: too many codes asked for in the last hour. Try again later.", 429)
    code = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
    approval_id, expires = str(uuid.uuid4()), now + TTL
    sb.table("outreach_approvals").update({"expires_at": now.isoformat()}) \
        .is_("used_at", "null").gt("expires_at", now.isoformat()).execute()
    sb.table("outreach_approvals").insert({
        "id": approval_id, "kind": kind, "camp_ids": sorted(str(p.camp["id"]) for p in prepared),
        "emails_hash": emails_hash(prepared), "code_hash": _hash(approval_id, code), "requested_by": by,
        "tries": 0, "created_at": now.isoformat(), "expires_at": expires.isoformat(), "used_at": None,
    }).execute()
    if not await get_mailer().send(_email(to, f"{code[:4]}-{code[4:]}", kind, prepared, by)):
        raise ApprovalError("Nothing sent: the email with the approval code didn't go out. Try again.", 503)
    return expires


def use(code: str, kind: str, prepared: list[Any]) -> None:
    """Spend the code on this batch, or raise. It's spent before the first email goes out, so two
    calls with the same code can't both send."""
    sb, now = get_supabase(), _now()
    rows = [r for r in sb.table("outreach_approvals").select("*").is_("used_at", "null")
            .gt("expires_at", now.isoformat()).execute().data or [] if _ts(r["expires_at"]) > now]
    if not rows:
        raise ApprovalError("Nothing sent: no code is waiting. It expired, was used, or was never asked for. Ask for a new one.")
    row = max(rows, key=lambda r: _ts(r["created_at"]))
    if row["tries"] >= MAX_TRIES:
        raise ApprovalError("Nothing sent: too many wrong codes. Ask for a new one.")
    if not hmac.compare_digest(row["code_hash"], _hash(str(row["id"]), code)):
        sb.table("outreach_approvals").update({"tries": row["tries"] + 1}).eq("id", row["id"]).execute()
        raise ApprovalError("Nothing sent: that isn't the code.")
    if row["kind"] != kind or sorted(row["camp_ids"]) != sorted(str(p.camp["id"]) for p in prepared):
        raise ApprovalError("Nothing sent: that code is for a different list of camps.")
    if row["emails_hash"] != emails_hash(prepared):
        raise ApprovalError("Nothing sent: a listing, an address or the wording changed after Andrew was asked. "
                            "Ask for a new code.", 409)
    spent = sb.table("outreach_approvals").update({"used_at": now.isoformat()}) \
        .eq("id", row["id"]).is_("used_at", "null").execute()
    if not spent.data:
        raise ApprovalError("Nothing sent: that code was already used.")

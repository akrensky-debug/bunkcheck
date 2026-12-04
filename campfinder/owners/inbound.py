"""
Owners' replies, received by Resend and forwarded to the person who reads them.

Camp owner emails say "reply to this email"; OWNER_REPLY_TO points those replies at an
address on a domain where Resend receives mail (owners@mail.bunkcheck.ai). Resend calls
POST /api/v1/internal/resend-inbound with an `email.received` event, signed the Svix way.
We fetch the message and forward it to OWNER_FORWARD_TO, so no personal address is ever
in an email a camp sees.

With OWNER_UPDATES_FROM_MAIL=1 the reply also goes to listing updates by email
(campfinder/owners/updates.py), which proposes changes for a person to apply.

Settings: RESEND_WEBHOOK_SECRET (the webhook's signing secret, whsec_...), OWNER_FORWARD_TO,
RESEND_API_KEY, EMAIL_MODE=resend.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import html
import os
import time
from email.utils import parseaddr
from typing import Any, Awaitable, Callable

from campfinder.emails import layout
from campfinder.mailer import Email, get_mailer

TOLERANCE_SECONDS = 5 * 60
Fetch = Callable[[str], Awaitable[dict[str, Any]]]


def verify(secret: str, msg_id: str | None, timestamp: str | None, signature: str | None, body: bytes,
           now: float | None = None) -> bool:
    """Svix signature check: HMAC-SHA256 over "id.timestamp.body" with the base64 key after whsec_."""
    if not (secret and msg_id and timestamp and signature):
        return False
    try:
        if abs((now or time.time()) - int(timestamp)) > TOLERANCE_SECONDS:
            return False
        key = base64.b64decode(secret.removeprefix("whsec_"))
    except ValueError:
        return False
    expected = base64.b64encode(hmac.new(key, f"{msg_id}.{timestamp}.".encode() + body, hashlib.sha256).digest()).decode()
    return any(hmac.compare_digest(expected, part.split(",", 1)[1])
               for part in signature.split() if part.startswith("v1,"))


async def fetch_received(email_id: str) -> dict[str, Any]:
    import httpx

    async with httpx.AsyncClient() as client:
        res = await client.get(f"https://api.resend.com/emails/receiving/{email_id}",
                               headers={"Authorization": f"Bearer {os.environ.get('RESEND_API_KEY', '')}"}, timeout=15)
    res.raise_for_status()
    return res.json()


def review_block(update: dict[str, Any] | None) -> str:
    """What the listing reader made of the email, and the link to apply or close it. Empty when
    the email didn't go to listing updates."""
    if not update:
        return ""
    status, link = update.get("status"), update.get("link")
    if status == "proposed":
        top = "Bunkcheck read this as a listing update. Nothing changes until you apply it:"
    elif status == "needs_person":
        top = f"Bunkcheck didn't change anything. A person should read it: {update.get('reason') or 'see the email'}"
    elif status == "stopped":
        top = ("They asked us to stop emailing. The address is on the do-not-contact list, so no listing or "
               "season email goes to it again. Nothing else changed.")
    elif status == "applied":
        top = "Bunkcheck applied this update (the sender is verified and auto-apply is on):"
    else:
        top = f"Listing updates: {status}"
    lines = "".join(f"  {line}\n" for line in update.get("lines") or [])
    act = (f"\nReview it, then apply or close it (the link works for 14 days):\n{link}\n" if link else "")
    return f"{top}\n{lines}{act}\n----- The owner's email -----\n\n"


def forwarded(msg: dict[str, Any], to: str, update: dict[str, Any] | None = None) -> Email:
    sender = msg.get("from") or "unknown sender"
    subject = msg.get("subject") or "(no subject)"
    body = msg.get("text") or ""
    head = (f"From: {sender}\nTo: {', '.join(msg.get('to') or [])}\nDate: {msg.get('created_at', '')}\n"
            f"Subject: {subject}\n\n"
            f"Replying to this goes to {parseaddr(sender)[1] or sender} from your own address.\n\n")
    review = review_block(update)
    attachments = msg.get("attachments") or []
    note = f"\n\n[{len(attachments)} attachment(s) not forwarded; see Resend > Emails > Receiving]" if attachments else ""
    text = head + review + body + note
    original_html = msg.get("html")
    link = (update or {}).get("link")
    button = layout.button("Review the update", link) if link else ""
    original = original_html if original_html else f"<pre style='white-space:pre-wrap;font:inherit;margin:0'>{html.escape(body)}</pre>"
    page = layout.wrap(
        f'<pre style="white-space:pre-wrap;font:14px/1.55 {layout.FONT};margin:0 0 16px">{html.escape(head + review)}</pre>'
        + button + layout.box(original) + (f"<p>{html.escape(note.strip())}</p>" if note else ""),
        preheader=f"{sender}: {subject}",
        why="You get this because this address reads replies to Bunkcheck's camp emails (OWNER_FORWARD_TO).")
    label = "Owner update" if (update or {}).get("status") == "proposed" else "Owner reply"
    return Email(to=to, subject=f"{label}: {subject}", html=page, text=text, reply_to=parseaddr(sender)[1] or None,
                 from_name=layout.BUNKCHECK)


async def _listing_update(msg: dict[str, Any], sender: str) -> dict[str, Any] | None:
    """Hand the email to listing updates. Never stops the forward: an owner's email reaching a
    person matters more than the proposal."""
    from campfinder.owners import updates

    auth = msg.get("authentication") or {}
    try:
        row = await updates.receive(sender, msg.get("text") or "", subject=msg.get("subject"),
                                    message_id=msg.get("message_id"), sender_verified=auth.get("dmarc") == "pass")
        lines = updates.proposal_lines(row) if row.get("proposal") else []
        link = updates.issue_review_link(row)
    except Exception as e:  # noqa: BLE001: the forward goes out whatever happens here
        return {"id": None, "status": "error", "reason": f"Listing updates failed ({type(e).__name__}); read it by hand"}
    return {"id": str(row["id"]), "status": row["status"], "reason": row.get("reason"), "lines": lines, "link": link}


def delivery_problem(event: dict[str, Any]) -> dict[str, Any]:
    """A hard bounce or a spam complaint: never send outreach to that address again. A soft
    (transient) bounce may deliver next time, so it changes nothing."""
    from campfinder.owners import outreach

    data = event.get("data") or {}
    if event["type"] == "email.bounced":
        bounce = data.get("bounce") or {}
        if bounce.get("type") != "Permanent":
            return {"status": f"ignored: {bounce.get('type') or 'unknown'} bounce"}
        reason, note = "bounced", f"{bounce.get('subType') or ''}: {bounce.get('message') or ''}".strip(": ")
    else:
        reason, note = "complained", "marked our email as spam"
    to = [parseaddr(a)[1].lower() for a in data.get("to") or [] if parseaddr(a)[1]]
    for address in to:
        outreach.suppress(address, reason, source="resend webhook",
                          note=f"{note}; subject: {data.get('subject') or ''}"[:500])
    return {"status": f"do not contact: {reason}", "emails": to}


async def handle(event: dict[str, Any], fetch: Fetch | None = None) -> dict[str, Any]:
    """Forward one received email, or record a bounce or complaint. Returns what happened, for
    the webhook's response."""
    if event.get("type") in ("email.bounced", "email.complained"):
        return delivery_problem(event)
    if event.get("type") != "email.received":
        return {"status": "ignored"}
    email_id = (event.get("data") or {}).get("email_id")
    if not email_id:
        return {"status": "ignored"}
    msg = await (fetch or fetch_received)(email_id)
    sender = parseaddr(msg.get("from") or "")[1].lower()
    forward_to = os.environ.get("OWNER_FORWARD_TO", "").strip()
    own = os.environ.get("EMAIL_FROM", "hello@mail.bunkcheck.ai")
    if not forward_to:
        return {"status": "not forwarded: OWNER_FORWARD_TO is not set"}
    if sender in (forward_to.lower(), parseaddr(own)[1].lower()):
        return {"status": "skipped: our own address"}   # never loop
    from campfinder.owners import outreach

    if sender and outreach.is_stop_reply(msg.get("text") or ""):
        # "Stop": no more outreach to this address. Still forwarded, so a person sees it.
        outreach.suppress(sender, "asked", source="reply", note=(msg.get("subject") or "")[:500])
        update: dict[str, Any] | None = {"id": None, "status": "stopped"}
    elif os.environ.get("OWNER_UPDATES_FROM_MAIL") == "1" and sender:
        # Read first, so the forwarded copy carries the proposal and the review link.
        update = await _listing_update(msg, sender)
    else:
        update = None
    result: dict[str, Any] = {"status": "forwarded" if await get_mailer().send(forwarded(msg, forward_to, update))
                              else "not forwarded: mailer is off"}
    if update:
        result["update"] = {"id": update["id"], "status": update["status"]}
    return result

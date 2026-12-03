"""
Hearts: save a camp and hear when its registration date is posted, the day before it opens,
and when it opens. Like saving a home on a listings site, with no account.

A heart is a confirmed registration_alerts row, so the alert job (alerts/service.py) sends the
emails and the stop link in each one still works. What hearts add is a key per browser:

1. The first heart on a device asks for an email and sends the usual confirm link
   (service.sign_up). Nothing is sent until it is clicked.
2. Confirming (service.confirm) issues a key for that address. The page that confirmed keeps it
   in the browser's storage. We keep only its SHA-256.
3. With the key, a heart or un-heart is one tap: the address is already proven.

A key only adds and stops alerts for its own address and lists them. It never shows the
address in full. Limits: HEARTS_PER_DAY new hearts per key per day.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException

from campfinder.alerts import service
from campfinder.booking.service import camp_window
from campfinder.database import get_supabase

HEARTS_PER_DAY = 60
NO_KEY = "This device's hearts were reset. Heart a camp again to confirm your email."


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def issue_key(email: str) -> str:
    key = secrets.token_urlsafe(32)
    get_supabase().table("heart_keys").insert({"email": email, "key_hash": _hash(key)}).execute()
    return key


def _email_for(key: str | None) -> str:
    if not key or len(key) > 128:
        raise HTTPException(status_code=401, detail=NO_KEY)
    rows = get_supabase().table("heart_keys").select("id,email,revoked_at").eq("key_hash", _hash(key)).execute().data
    if not rows or rows[0].get("revoked_at"):
        raise HTTPException(status_code=401, detail=NO_KEY)
    get_supabase().table("heart_keys").update({"last_used_at": _now().isoformat()}).eq("id", str(rows[0]["id"])).execute()
    return rows[0]["email"]


def _camp_wide(email: str) -> list[dict[str, Any]]:
    rows = get_supabase().table("registration_alerts").select("*").eq("email", email).execute().data or []
    return [r for r in rows if not r.get("session_id")]


def _on(row: dict[str, Any]) -> bool:
    return bool(row.get("confirmed_at")) and not row.get("unsubscribed_at")


def heart(key: str | None, camp_id: str) -> dict[str, Any]:
    email = _email_for(key)
    service._live_camp(camp_id)
    now = _now()
    mine = _camp_wide(email)
    row = next((r for r in mine if str(r["camp_id"]) == str(camp_id)), None)
    if row and _on(row):
        return {"camp_id": camp_id, "hearted": True}
    recent = [r for r in mine if r.get("confirmed_at")
              and now - service._parse_ts(r["confirmed_at"]) < timedelta(days=1)]
    if len(recent) >= HEARTS_PER_DAY:
        raise HTTPException(status_code=429, detail="That's a lot of hearts for one day. Try again tomorrow.")
    values = {"confirmed_at": now.isoformat(), "unsubscribed_at": None, "updated_at": now.isoformat()}
    sb = get_supabase()
    if row:
        sb.table("registration_alerts").update(values).eq("id", str(row["id"])).execute()
    else:
        sb.table("registration_alerts").insert({
            "camp_id": str(camp_id), "session_id": None, "email": email, "token": secrets.token_urlsafe(24),
            "confirm_sent_at": None, **values}).execute()
    return {"camp_id": camp_id, "hearted": True}


def unheart(key: str | None, camp_id: str) -> dict[str, Any]:
    email = _email_for(key)
    now = _now().isoformat()
    for r in _camp_wide(email):
        if str(r["camp_id"]) == str(camp_id) and not r.get("unsubscribed_at"):
            get_supabase().table("registration_alerts").update({"unsubscribed_at": now, "updated_at": now}) \
                .eq("id", str(r["id"])).execute()
    return {"camp_id": camp_id, "hearted": False}


def hearts(key: str | None) -> dict[str, Any]:
    """The camps this device's address has hearted, with the checked opening date if there is one."""
    email = _email_for(key)
    on = [r for r in _camp_wide(email) if _on(r)]
    camps = {}
    if on:
        rows = get_supabase().table("camps").select("id,slug,name,city,state,is_active") \
            .in_("id", [str(r["camp_id"]) for r in on]).execute().data or []
        camps = {str(c["id"]): c for c in rows if c.get("is_active") is not False}
    out = []
    for r in on:
        c = camps.get(str(r["camp_id"]))
        if not c:
            continue
        w = camp_window(str(c["id"]), None)
        verified = bool(w and w.get("verified"))
        out.append({"camp_id": str(c["id"]), "slug": c.get("slug"), "name": c["name"], "city": c.get("city"),
                    "state": c.get("state"), "opens_at": w["opens_at"] if verified else None})
    return {"email_hint": service._hint(email), "camps": sorted(out, key=lambda c: c["name"].lower())}

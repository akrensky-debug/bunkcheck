"""
The friend link: a parent shares the camps on their summer plan, read only (docs/summer-board.md).

Friends going matters to most parents, so the link answers one question: which camp, which week.
Everything else stays home. Left out on purpose: ages, notes, prices, care hours, the town, ideas
still being weighed, weeks away, and anything typed on the calendar. Kids' first names show only
if the parent turns them on, because the page says where a child will be and anyone holding the
link can open it.

The page is live: it shows the plan as it is when opened. It ends after EXPIRES_DAYS, when the
parent turns it off, or when they make a new link.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Any

from campfinder.config import get_settings
from campfinder.database import get_supabase
from campfinder.models.plan_share import PlanShare, PlanShareCreated, SharedCamp, SharedKid, SharedPlan
from campfinder.services import summer_board
from campfinder.services.errors import NotFound

EXPIRES_DAYS = 90
GONE = "This link has expired or was turned off by the family"
_RANK = {"registered": 0, "waitlisted": 1, "picked": 2}


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _ts(v: Any) -> datetime:
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def _live(row: dict[str, Any]) -> bool:
    return row.get("revoked_at") is None and _ts(row["expires_at"]) > datetime.now(timezone.utc)


def _view(row: dict[str, Any]) -> PlanShare:
    return PlanShare(show_names=row["show_names"], expires_at=_ts(row["expires_at"]),
                     open_count=row.get("open_count") or 0, last_opened_at=row.get("last_opened_at"))


def _rows(family_id: str) -> list[dict[str, Any]]:
    return get_supabase().table("plan_shares").select("*").eq("family_id", family_id).execute().data or []


def current(family_id: str) -> PlanShare | None:
    return next((_view(r) for r in _rows(family_id) if _live(r)), None)


def turn_off(family_id: str) -> bool:
    """Withdraw the live link. True if there was one."""
    live = [r["id"] for r in _rows(family_id) if _live(r)]
    for share_id in live:
        get_supabase().table("plan_shares").update(
            {"revoked_at": datetime.now(timezone.utc).isoformat()}).eq("id", share_id).execute()
    return bool(live)


def create(family_id: str, show_names: bool) -> PlanShareCreated:
    """A new link. The one before it stops working."""
    turn_off(family_id)
    token = secrets.token_urlsafe(24)
    now = datetime.now(timezone.utc)
    row = get_supabase().table("plan_shares").insert({
        "family_id": family_id, "show_names": show_names, "token_hash": _hash(token),
        "expires_at": (now + timedelta(days=EXPIRES_DAYS)).isoformat(), "created_at": now.isoformat(),
    }).execute().data[0]
    return PlanShareCreated(share=_view(row), url=f"{get_settings().frontend_url.rstrip('/')}/plan/{token}")


def open_plan(token: str) -> SharedPlan:
    """What a friend sees. The same answer for an unknown, expired or withdrawn link."""
    sb = get_supabase()
    rows = sb.table("plan_shares").select("*").eq("token_hash", _hash(token)).execute().data
    if not rows or not _live(rows[0]):
        raise NotFound(GONE)
    share = rows[0]
    sb.table("plan_shares").update({
        "open_count": (share.get("open_count") or 0) + 1, "last_opened_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", share["id"]).execute()
    return SharedPlan(kids=_kids(str(share["family_id"]), share["show_names"]), expires_at=_ts(share["expires_at"]))


def _kids(family_id: str, show_names: bool) -> list[SharedKid]:
    profile = summer_board._profile(family_id)
    names = [k["name"] for k in profile.get("kids") or [] if k.get("name")]
    camps: dict[str, list[SharedCamp]] = {n.lower(): [] for n in names}

    registrations = summer_board._registrations(family_id)
    cities = summer_board._by_id("camps", "id,city", {str(r["camp_id"]) for r in registrations})
    for reg in registrations:
        # A registration with no child on it belongs to an only child, and otherwise to nobody we can name.
        child = (reg.get("child_name") or (names[0] if len(names) == 1 else "")).lower()
        if child in camps:
            camps[child].append(SharedCamp(
                camp_id=reg["camp_id"], name=reg["name"], city=cities.get(str(reg["camp_id"]), {}).get("city"),
                start_date=reg["start"], end_date=reg["end"],
                dates_posted=True, status=reg["status"]))

    for row, pick in summer_board._picks(family_id):
        child = row["child_name"].lower()
        if pick.state != "chosen" or child not in camps:
            continue
        posted = bool(pick.start_date and pick.end_date and not pick.last_season)
        week = date.fromisoformat(str(row["week_of"])[:10])
        start, end = (pick.start_date, pick.end_date) if posted else (week, week + timedelta(days=4))
        if any(c.camp_id == pick.camp_id and c.start_date <= end and c.end_date >= start for c in camps[child]):
            continue  # already registered for the camp they picked
        camps[child].append(SharedCamp(camp_id=pick.camp_id, name=pick.name, city=pick.city, start_date=start,
                                       end_date=end, dates_posted=posted, status="picked"))

    return [SharedKid(label=n if show_names else f"Kid {i}",
                      camps=sorted(camps[n.lower()], key=lambda c: (c.start_date, _RANK[c.status], c.name)))
            for i, n in enumerate(names, 1)]

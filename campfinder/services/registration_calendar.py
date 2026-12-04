"""The public registration calendar: when each camp's registration opens, for parents.

Only dates a person checked against the camp's own site (registration_windows.verified), the
same rule the home page list and the alerts follow. One row per camp: its next opening, or, if
every checked date has passed in the last RECENT_DAYS, the latest one marked as already open.

The notes column holds how the date was found ("From the camp's site, checked 2026-11-13:
"..."; date is for new families; ...; verified by Andrew Krensky on 2026-12-03"). The calendar
shows the latest check date and who the date is for, so parse those two out rather than show
the notes.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

from campfinder.booking.service import local_tz
from campfinder.config import get_settings
from campfinder.database import get_supabase
from campfinder.services.calendar import ics_escape, ics_fold
from campfinder.services.season import planning_year

RECENT_DAYS = 14

# When the page was read, and when a person last checked the date against it.
_CHECKED = re.compile(r"(?:checked|verified by [^;]*? on) (\d{4}-\d{2}-\d{2})")
_FOR = re.compile(r"date is for ([^;(]+)")
_OWNER = re.compile(r"^From the owner")


def _ts(value: Any) -> datetime:
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def checked_on(notes: str | None) -> str | None:
    """The latest day anyone checked the date on the camp's site: a person's later check wins
    over the day the page was first read."""
    return max(_CHECKED.findall(notes or ""), default=None)


def opens_for(notes: str | None) -> str | None:
    """Who the date is for, when it isn't everyone: "new families", "lottery entries"."""
    m = _FOR.search(notes or "")
    who = m.group(1).strip().rstrip(".") if m else ""
    return None if not who or who.lower() == "everyone" else who


def has_time(opens_at: datetime) -> bool:
    """Midnight local is how we store a day the camp gave without a time."""
    local = opens_at.astimezone(local_tz())
    return (local.hour, local.minute) != (0, 0)


def openings(now: datetime | None = None, recent_days: int = RECENT_DAYS) -> list[dict[str, Any]]:
    """Checked openings, soonest first: recently opened ones (status "open") then those ahead."""
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(days=recent_days)
    db = get_supabase()
    rows = (db.table("registration_windows").select("id,camp_id,opens_at,closes_at,source_url,notes")
            .eq("verified", True).gte("opens_at", since.isoformat()).order("opens_at").execute().data or [])
    per_camp: dict[str, dict[str, Any]] = {}
    for w in rows:
        cid, at = str(w["camp_id"]), _ts(w["opens_at"])
        held = per_camp.get(cid)
        # The next opening wins; with none ahead, the most recent one.
        if held is None or (_ts(held["opens_at"]) < now and (at >= now or at > _ts(held["opens_at"]))):
            per_camp[cid] = w
    if not per_camp:
        return []
    camps = (db.table("camps").select("id,slug,name,city,state,is_active")
             .in_("id", list(per_camp)).execute().data or [])
    live = {str(c["id"]): c for c in camps if c.get("is_active")}
    out = []
    for cid, w in per_camp.items():
        camp = live.get(cid)
        if not camp:
            continue
        at = _ts(w["opens_at"])
        out.append({
            "id": str(w["id"]), "camp_id": cid, "slug": camp.get("slug"), "name": camp["name"],
            "city": camp.get("city"), "state": camp.get("state"),
            "opens_at": at.isoformat(), "has_time": has_time(at), "status": "open" if at < now else "upcoming",
            "opens_for": opens_for(w.get("notes")), "source_url": w.get("source_url"),
            "checked_on": checked_on(w.get("notes")), "from_owner": bool(_OWNER.match(w.get("notes") or "")),
        })
    return sorted(out, key=lambda o: o["opens_at"])


def not_posted(region: str, today: datetime | None = None) -> list[dict[str, Any]]:
    """Live camps in `region` with no checked opening date for the summer being planned, by name.
    Parents heart these to hear when the date is posted."""
    year = planning_year((today or datetime.now(timezone.utc)).date())
    season_start = datetime(year - 1, 7, 1, tzinfo=timezone.utc).isoformat()
    db = get_supabase()
    camps = (db.table("camps").select("id,slug,name,city,state,is_active,region")
             .eq("region", region).execute().data or [])
    live = [c for c in camps if c.get("is_active")]
    if not live:
        return []
    posted = {str(w["camp_id"]) for w in (db.table("registration_windows").select("camp_id,opens_at")
              .eq("verified", True).gte("opens_at", season_start)
              .in_("camp_id", [c["id"] for c in live]).execute().data or [])}
    return sorted(({"camp_id": str(c["id"]), "slug": c.get("slug"), "name": c["name"], "city": c.get("city"),
                    "state": c.get("state")} for c in live if str(c["id"]) not in posted),
                  key=lambda c: c["name"].lower())


def _camp_url(o: dict[str, Any]) -> str:
    return f"{get_settings().frontend_url.rstrip('/')}/camps/{o['slug'] or o['camp_id']}"


def build_ics(rows: list[dict[str, Any]]) -> str:
    """Upcoming openings as a feed parents subscribe to. A timed opening is a 30-minute event
    at that time; a day-only one is an all-day event."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Bunkcheck//Registration Calendar//EN",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Camp registration opens (Bunkcheck)",
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
    ]
    for o in rows:
        if o["status"] != "upcoming":
            continue
        at = _ts(o["opens_at"])
        if o["has_time"]:
            start = at.astimezone(timezone.utc)
            when = [f"DTSTART:{start:%Y%m%dT%H%M%SZ}", f"DTEND:{start + timedelta(minutes=30):%Y%m%dT%H%M%SZ}"]
        else:
            day = at.astimezone(local_tz()).date()
            when = [f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}"]
        who = f" ({o['opens_for']})" if o.get("opens_for") else ""
        place = ", ".join(x for x in (o.get("city"), o.get("state")) if x)
        notes = [f"Registration opens for {o['name']}{who}.", f"Bunkcheck: {_camp_url(o)}"]
        if o.get("source_url"):
            notes.append(f"The camp's own page: {o['source_url']}")
        lines += [
            "BEGIN:VEVENT", f"UID:registration-{o['id']}@bunkcheck", f"DTSTAMP:{stamp}", *when,
            f"SUMMARY:{ics_escape('Registration opens: ' + o['name'])}",
            f"DESCRIPTION:{ics_escape(chr(10).join(notes))}", f"URL:{_camp_url(o)}",
        ]
        if place:
            lines.append(f"LOCATION:{ics_escape(place)}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(ics_fold(line) for line in lines) + "\r\n"

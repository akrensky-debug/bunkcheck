"""
The Monday and Tuesday re-read: has a camp posted the day registration opens?

Each run day, from 5am to noon local time, every hourly tick reads the next PER_TICK camps not
yet read that day (Providence and Boston to start: WATCH_REGIONS). For each camp it fetches its
registration page, website and the page its current date came from, with the repo's fetcher
(a refusal is final). A page whose text hasn't changed since the last read is skipped. A
changed page's registration paragraphs go to Claude (read.py), and a date counts only if its
quote is on the page.

A date that differs from the camp's checked date becomes a finding. When the day's pass is done,
one email to OWNER_FORWARD_TO lists the findings, each with a link to put it on the calendar or
say it's wrong. Putting it on the calendar is the person's check: it writes a verified
registration_windows row, and the alert job emails every parent who hearted the camp.
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import logging
import os
import re
import secrets
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

from campfinder.booking.service import local_tz
from campfinder.config import get_settings
from campfinder.database import get_supabase
from campfinder.ingest.fetch import FetchError, Refused, Source, fetch
from campfinder.emails import layout
from campfinder.mailer import Email, get_mailer
from campfinder.services.season import planning_year
from campfinder.watch import read

log = logging.getLogger(__name__)

RUN_DAYS = (0, 1)            # Monday, Tuesday
START_HOUR, END_HOUR = 5, 12  # local; ticks in this window read the next camps
PER_TICK = 40
CONCURRENCY = 6
REVIEW_FOR = timedelta(days=21)

Fetcher = Callable[[str], Awaitable[Source]]
Reader = Callable[..., Awaitable[read.Found | None]]


def regions() -> list[str]:
    raw = os.environ.get("WATCH_REGIONS", "Providence, RI;Boston, MA")
    return [r.strip() for r in raw.split(";") if r.strip()]


def is_run_time(now: datetime) -> bool:
    local = now.astimezone(local_tz())
    return local.weekday() in RUN_DAYS and START_HOUR <= local.hour < END_HOUR


def _day_start(now: datetime) -> datetime:
    local = now.astimezone(local_tz())
    return datetime.combine(local.date(), time(0), tzinfo=local_tz()).astimezone(timezone.utc)


def _ts(v: Any) -> datetime | None:
    if not v:
        return None
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _camps() -> list[dict[str, Any]]:
    rows = get_supabase().table("camps").select("id,name,slug,city,state,region,is_active,registration_url,website_url") \
        .in_("region", regions()).execute().data or []
    return sorted((c for c in rows if c.get("is_active")), key=lambda c: c["name"].lower())


def _season_windows(camp_id: str, season: int) -> list[dict[str, Any]]:
    start = datetime(season - 1, 7, 1, tzinfo=timezone.utc)
    rows = get_supabase().table("registration_windows").select("*").eq("camp_id", camp_id).execute().data or []
    return [w for w in rows if not w.get("session_id") and _ts(w["opens_at"]) and _ts(w["opens_at"]) >= start]


# Registration portals: sign-up apps that build their pages in the browser and rarely print the
# day registration opens. On 29 December they were most of the pages that came back empty. The
# camp's own website is read instead.
PORTALS = re.compile(
    r"(^|\.)(campbrainregistration\.com|campintouch\.com|ryzer\.com|enrollsy\.com|recdesk\.com|veracross\.com"
    r"|my\.site\.com|gosignmeup\.com|learningstream\.com)$", re.I)


def is_portal(url: str) -> bool:
    return bool(PORTALS.search(urlparse(url).hostname or ""))


def _urls(camp: dict[str, Any], windows: list[dict[str, Any]]) -> list[str]:
    seen: list[str] = []
    for u in [camp.get("registration_url"), *[w.get("source_url") for w in windows], camp.get("website_url")]:
        if u and u.startswith(("http://", "https://")) and u not in seen and not is_portal(u):
            seen.append(u)
    return seen[:3]


def opens_at(f: dict[str, Any] | read.Found) -> datetime:
    get = (lambda k: getattr(f, k)) if isinstance(f, read.Found) else f.get
    day = get("opens_on")
    day = day if isinstance(day, date) else date.fromisoformat(str(day))
    t = time.fromisoformat(get("opens_time")) if get("opens_time") else time(0)
    return datetime.combine(day, t, tzinfo=local_tz())


def _same(found: read.Found, window: dict[str, Any] | None) -> bool:
    return bool(window and window.get("verified") and _ts(window["opens_at"]) == opens_at(found))


def due(now: datetime) -> list[dict[str, Any]]:
    """Camps not read yet today: none of their pages has a check since local midnight."""
    start = _day_start(now)
    pages = get_supabase().table("registration_watch_pages").select("camp_id,last_checked_at").execute().data or []
    done = {str(p["camp_id"]) for p in pages if (_ts(p.get("last_checked_at")) or start - timedelta(1)) >= start}
    return [c for c in _camps() if str(c["id"]) not in done]


async def _check_camp(camp: dict[str, Any], now: datetime, season: int, fetcher: Fetcher, reader: Reader,
                      dry_run: bool) -> dict[str, Any]:
    sb = get_supabase()
    windows = _season_windows(str(camp["id"]), season)
    current = next((w for w in windows if w.get("verified")), windows[0] if windows else None)
    known = {(p["url"]): p for p in sb.table("registration_watch_pages").select("*")
             .eq("camp_id", str(camp["id"])).execute().data or []}
    out: dict[str, Any] = {"camp": camp["name"], "pages": {}, "finding": None}
    for url in _urls(camp, windows):
        status, err, digest, found = "read", None, None, None
        try:
            source = await fetcher(url)
            digest = _hash(read.norm(source.text))
            if known.get(url, {}).get("content_hash") == digest:
                status = "unchanged"
            else:
                found = await reader(camp["name"], source.url, source.text, season, now.astimezone(local_tz()).date())
        except Refused as e:
            status, err = "refused", str(e)[:300]
        except (FetchError, ValueError) as e:
            status, err = "failed", str(e)[:300]
        out["pages"][url] = status
        if not dry_run:
            row = {"camp_id": str(camp["id"]), "url": url, "last_checked_at": now.isoformat(), "last_status": status,
                   "last_error": err}
            if digest:
                row["content_hash"] = digest
            if url in known:
                sb.table("registration_watch_pages").update(row).eq("id", str(known[url]["id"])).execute()
            else:
                sb.table("registration_watch_pages").insert(row).execute()
        if found and not out["finding"]:
            if _same(found, current):
                out["finding"] = "same as the calendar"
                continue
            open_rows = [f for f in sb.table("registration_findings").select("*").eq("camp_id", str(camp["id"]))
                         .execute().data or [] if f["status"] in ("new", "emailed")]
            if any(str(f["opens_on"]) == found.opens_on.isoformat() and f.get("opens_time") == found.opens_time
                   for f in open_rows):
                out["finding"] = "already waiting for a person"
                continue
            out["finding"] = f"{found.opens_on} {found.opens_time or ''}".strip()
            if not dry_run:
                sb.table("registration_findings").insert({
                    "camp_id": str(camp["id"]), "url": source.url, "season_year": found.season_year,
                    "opens_on": found.opens_on.isoformat(), "opens_time": found.opens_time,
                    "opens_for": found.opens_for, "quote": found.quote, "note": found.note}).execute()
    return out


async def run(now: datetime | None = None, dry_run: bool = False, *, limit: int = PER_TICK, force: bool = False,
              fetcher: Fetcher | None = None, reader: Reader | None = None) -> dict[str, Any]:
    """One slice of the day's pass. Outside run time it does nothing unless forced."""
    now = now or datetime.now(timezone.utc)
    if not (force or is_run_time(now)):
        return {"ran": False}
    season = planning_year(now.astimezone(local_tz()).date())
    fetcher = fetcher or (lambda u: fetch(u, browser_fallback=False))
    reader = reader or read.read_page
    batch = due(now)[:limit]
    gate = asyncio.Semaphore(CONCURRENCY)

    async def one(c: dict[str, Any]) -> dict[str, Any]:
        async with gate:
            try:
                return await _check_camp(c, now, season, fetcher, reader, dry_run)
            except Exception as e:  # noqa: BLE001: one camp never stops the pass
                log.warning("watch: %s failed: %s", c["name"], type(e).__name__)
                return {"camp": c["name"], "error": type(e).__name__}

    closed = 0 if dry_run else close_settled(now)
    results = await asyncio.gather(*(one(c) for c in batch))
    left = len(due(now)) if not dry_run else max(0, len(due(now)) - len(batch))
    # Every later tick runs the digest too, so findings that failed to send go out then. The
    # broken links have no "emailed" mark, so they go only with the tick that finished the pass.
    sent = 0 if dry_run or left else await send_digest(now, links=bool(batch))
    return {"ran": True, "season": season, "read": len(batch), "left_today": left, "digest_findings": sent,
            "closed_already_on_calendar": closed,
            "findings": [r for r in results if r.get("finding") and r["finding"][0].isdigit()]}


SETTLED_BY = "already on the calendar"


def close_settled(now: datetime) -> int:
    """Close open findings whose date is already a checked date on the calendar, put there another
    way (a session's re-read, the owner). Nobody needs to check them again, so the email skips them."""
    sb = get_supabase()
    rows = [f for f in sb.table("registration_findings").select("*").execute().data or []
            if f["status"] in ("new", "emailed")]
    closed = 0
    for f in rows:
        windows = _season_windows(str(f["camp_id"]), int(f["season_year"]))
        if any(w.get("verified") and _ts(w["opens_at"]) == opens_at(f) for w in windows):
            sb.table("registration_findings").update(
                {"status": "applied", "handled_by": SETTLED_BY, "handled_at": now.isoformat()}).eq("id", str(f["id"])).execute()
            closed += 1
    return closed


# ---------------------------------------------------------------------------
# The email to a person, and the review link
# ---------------------------------------------------------------------------

def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _when(f: dict[str, Any]) -> str:
    at = opens_at(f)
    day = f"{at:%a %b} {at.day}, {at.year}"
    return day if not f.get("opens_time") else f"{day} at {at.strftime('%I:%M %p').lstrip('0').lower()}"


def broken_links(now: datetime) -> list[dict[str, Any]]:
    """Listing links that answered 404 on today's pass: the camp moved the page, so the listing
    needs its new address. Each is {camp, url}, by camp name."""
    sb = get_supabase()
    start = _day_start(now)
    pages = [p for p in sb.table("registration_watch_pages").select("camp_id,url,last_status,last_error,last_checked_at")
             .execute().data or []
             if p.get("last_status") == "failed" and "returned 404" in (p.get("last_error") or "")
             and (_ts(p.get("last_checked_at")) or start - timedelta(1)) >= start]
    if not pages:
        return []
    camps = {str(c["id"]): c for c in sb.table("camps").select("id,name,is_active")
             .in_("id", list({str(p["camp_id"]) for p in pages})).execute().data or [] if c.get("is_active")}
    return sorted(({"camp": camps[str(p["camp_id"])]["name"], "url": p["url"]} for p in pages
                   if str(p["camp_id"]) in camps), key=lambda b: (b["camp"].lower(), b["url"]))


async def send_digest(now: datetime, links: bool = True) -> int:
    """Email the findings nobody has seen yet, once the day's pass is done, with any listing links
    that broke when `links` is set (run sets it only on the tick that finished the pass, so the
    links go out once a day at most). Returns how many findings went out. With no findings, the
    broken links still go out on Mondays, so a link that stays broken comes up once a week."""
    to = os.environ.get("OWNER_FORWARD_TO", "").strip()
    sb = get_supabase()
    new = [f for f in sb.table("registration_findings").select("*").execute().data or [] if f["status"] == "new"]
    broken = broken_links(now) if links else []
    if not to or not (new or (broken and now.astimezone(local_tz()).weekday() == 0)):
        return 0
    camps = {str(c["id"]): c for c in sb.table("camps").select("id,name,city,state")
             .in_("id", [str(f["camp_id"]) for f in new]).execute().data or []} if new else {}
    site = get_settings().frontend_url.rstrip("/")
    items = []
    for f in sorted(new, key=lambda f: str(f["opens_on"])):
        token = secrets.token_urlsafe(24)
        f["_link"] = f"{site}/dates/review/{token}"
        f["_camp"] = camps.get(str(f["camp_id"]), {}).get("name", "A camp")
        items.append((f, token))
    day = f"{now.astimezone(local_tz()):%A}"
    text = (f"The {day} re-read found {len(items)} registration "
            f"date{'s' if len(items) != 1 else ''} to check. Open each camp's page, then put the date on the "
            "calendar or mark it wrong. Parents who hearted the camp hear only after you do.\n\n") if items else (
            f"The {day} re-read found no new registration dates, but {len(broken)} listing "
            f"link{'s' if len(broken) != 1 else ''} no longer work{'' if len(broken) != 1 else 's'}.\n\n")
    rows = ""
    for f, _ in items:
        who = f" (for {f['opens_for']})" if f.get("opens_for") else ""
        text += f"{f['_camp']}: {_when(f)}{who}\n  \"{f['quote']}\"\n  {f['url']}\n  Check it: {f['_link']}\n\n"
        rows += layout.box(f"<strong>{html.escape(f['_camp'])}</strong>: {html.escape(_when(f) + who)}<br>"
                           f"&ldquo;{html.escape(f['quote'])}&rdquo;<br>"
                           f"{layout.link('The camp' + chr(39) + 's page', f['url'])} &middot; "
                           f"{layout.link('Check it', f['_link'])}")
    if broken:
        intro = (f"Listing links that no longer work ({len(broken)}): each page answered 404, so the camp "
                 "probably moved it. Find the new page on the camp's site and update the listing.")
        text += intro + "\n" + "".join(f"  {b['camp']}: {b['url']}\n" for b in broken) + "\n"
        rows += f"<p>{html.escape(intro)}</p>" + layout.box("<br>".join(
            f"<strong>{html.escape(b['camp'])}</strong>: {layout.link('The old link', b['url'])}" for b in broken))
    first_line = text.split(chr(10))[0]
    subject = (f"Registration dates to check: {len(items)}" if items
               else f"Listing links to fix: {len(broken)}")
    email = Email(to=to, subject=subject, text=text,
                  html=layout.wrap(f"<p>{html.escape(first_line)}</p>{rows}", preheader=first_line,
                                   why="You get this because this address reads registration date findings "
                                       "for Bunkcheck (OWNER_FORWARD_TO)."),
                  from_name=layout.BUNKCHECK)
    if not await get_mailer().send(email):
        return 0
    for f, token in items:
        sb.table("registration_findings").update({"status": "emailed", "review_token_hash": _token_hash(token)}) \
            .eq("id", str(f["id"])).execute()
    return len(items)


def by_token(token: str) -> dict[str, Any] | None:
    if not token or len(token) > 64:
        return None
    rows = get_supabase().table("registration_findings").select("*").eq("review_token_hash", _token_hash(token)) \
        .execute().data or []
    if not rows or (_ts(rows[0]["found_at"]) or datetime.now(timezone.utc)) < datetime.now(timezone.utc) - REVIEW_FOR:
        return None
    return rows[0]


def view(f: dict[str, Any]) -> dict[str, Any]:
    camp = (get_supabase().table("camps").select("id,name,slug,city,state").eq("id", str(f["camp_id"]))
            .execute().data or [{}])[0]
    current = next(iter(sorted(_season_windows(str(f["camp_id"]), int(f["season_year"])),
                               key=lambda w: not w.get("verified"))), None)
    return {"status": f["status"], "camp": camp, "when": _when(f), "opens_at": opens_at(f).isoformat(),
            "opens_for": f.get("opens_for"), "quote": f["quote"], "note": f.get("note"), "url": f["url"],
            "found_at": f["found_at"], "handled_by": f.get("handled_by"),
            "calendar_now": ({"opens_at": current["opens_at"], "verified": bool(current.get("verified"))}
                             if current else None)}


def apply(f: dict[str, Any], by: str) -> dict[str, Any]:
    """Put the date on the calendar: a verified window for the camp's season, replacing the old one."""
    if f["status"] in ("applied", "rejected"):
        return view(f)
    sb = get_supabase()
    now = datetime.now(timezone.utc)
    who = f"; date is for {f['opens_for']}" if f.get("opens_for") else ""
    notes = (f"From the camp's site, checked {now.astimezone(local_tz()).date().isoformat()}: \"{f['quote']}\"{who}; "
             f"found by the re-read, verified by {by}")
    values = {"opens_at": opens_at(f).astimezone(timezone.utc).isoformat(), "source_url": f["url"], "verified": True,
              "notes": notes[:2000], "updated_at": now.isoformat()}
    windows = _season_windows(str(f["camp_id"]), int(f["season_year"]))
    if windows:
        sb.table("registration_windows").update(values).eq("id", str(windows[0]["id"])).execute()
    else:
        sb.table("registration_windows").insert({"camp_id": str(f["camp_id"]), "session_id": None, **values}).execute()
    sb.table("registration_findings").update({"status": "applied", "handled_by": by, "handled_at": now.isoformat()}) \
        .eq("id", str(f["id"])).execute()
    return view({**f, "status": "applied", "handled_by": by})


def reject(f: dict[str, Any], by: str) -> dict[str, Any]:
    if f["status"] not in ("applied", "rejected"):
        get_supabase().table("registration_findings").update(
            {"status": "rejected", "handled_by": by, "handled_at": datetime.now(timezone.utc).isoformat()}) \
            .eq("id", str(f["id"])).execute()
        f = {**f, "status": "rejected", "handled_by": by}
    return view(f)

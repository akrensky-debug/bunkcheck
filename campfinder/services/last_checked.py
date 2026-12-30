"""When we last checked a registration date on the camp's website, and which page we read.

A parent sees it as "Last checked Dec 8, 11:08 a.m." with a link to the page. Two things count
as a check:

- The Monday and Tuesday re-read (campfinder/watch) read the page the date came from and found
  its text unchanged, and no different date it found is waiting for a person. Then the date we
  show is still the one on the page, and we know the time we looked.
- A person checked the date against the page. The registration_windows notes record the day
  ("checked 2026-11-13", "verified by Andrew Krensky on 2026-12-03"), with no time.

The later of the two wins. A re-read that failed, was refused, or found the page changed is not a
check: we didn't see the date there, so it never moves "Last checked" forward.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

from campfinder.database import get_supabase

# When the page was read, and when a person last checked the date against it.
_CHECKED = re.compile(r"(?:checked|verified by [^;]*? on) (\d{4}-\d{2}-\d{2})")
OPEN_FINDINGS = ("new", "emailed")


def checked_on(notes: str | None) -> str | None:
    """The latest day a person checked the date on the camp's site, from the notes."""
    return max(_CHECKED.findall(notes or ""), default=None)


def _ts(value: Any) -> datetime | None:
    if not value:
        return None
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _same_page(a: str | None, b: str | None) -> bool:
    norm = lambda u: (u or "").strip().rstrip("/").lower().removeprefix("https://").removeprefix("http://").removeprefix("www.")  # noqa: E731
    return bool(a and b) and norm(a) == norm(b)


def for_windows(windows: list[dict[str, Any]]) -> list[dict[str, Any] | None]:
    """For each registration_windows row (needs camp_id, source_url, notes): {"at", "has_time",
    "url"}, or None when nothing on record counts as a check. In the same order as `windows`."""
    camp_ids = sorted({str(w["camp_id"]) for w in windows})
    if not camp_ids:
        return []
    db = get_supabase()
    pages = (db.table("registration_watch_pages").select("camp_id,url,last_checked_at,last_status")
             .in_("camp_id", camp_ids).execute().data or [])
    waiting = {str(f["camp_id"]) for f in (db.table("registration_findings").select("camp_id,status")
               .in_("camp_id", camp_ids).execute().data or []) if f.get("status") in OPEN_FINDINGS}
    out: list[dict[str, Any] | None] = []
    for w in windows:
        cid, source = str(w["camp_id"]), w.get("source_url")
        person = checked_on(w.get("notes"))
        reread = None
        if cid not in waiting:
            seen = [_ts(p.get("last_checked_at")) for p in pages
                    if str(p["camp_id"]) == cid and p.get("last_status") == "unchanged" and _same_page(p.get("url"), source)]
            reread = max((t for t in seen if t), default=None)
        if reread and (not person or reread.date() >= date.fromisoformat(person)):
            out.append({"at": reread.isoformat(), "has_time": True, "url": source})
        elif person:
            out.append({"at": person, "has_time": False, "url": source})
        else:
            out.append(None)
    return out

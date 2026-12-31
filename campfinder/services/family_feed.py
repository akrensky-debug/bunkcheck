"""
What a parent's own calendar link shows on top of the family calendar: trips, and the camps picked
on the summer planner but not booked yet (docs/summer-board.md).

For the owner and co-parents only. A caregiver's or viewer's link leaves these out: a sitter doesn't
need to know when the house is empty, or which camps are still being weighed.
"""

from __future__ import annotations

import hashlib
from typing import Any

from campfinder.services import summer_board

PARENTS = ("owner", "co_parent")


def _trips(profile: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for a in profile.get("away") or []:
        child = a.get("child_name")
        label = a.get("label") or "Away"
        # Trips have no id of their own. The same trip keeps the same one, so a calendar doesn't double it.
        key = f"{a['start_date']}|{a['end_date']}|{label}|{child or ''}"
        out.append({
            "id": f"trip-{hashlib.sha256(key.encode()).hexdigest()[:20]}",
            "title": f"{child}: {label}" if child else label,
            "start_date": str(a["start_date"]), "end_date": str(a["end_date"]), "child_name": child,
        })
    return out


def _picked(family_id: str, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    on_calendar = {(str(e["session_id"]), (e.get("child_name") or "").lower()) for e in events if e.get("session_id")}
    out, seen = [], set()
    for row, p in summer_board.chosen_picks(family_id):
        child = row["child_name"]
        key = (str(p.session_id), child.lower())
        # Booked camps are on the family calendar already. Last season's dates only stand in for a week.
        if not p.start_date or not p.end_date or p.last_season or key in seen \
                or key in on_calendar or (key[0], "") in on_calendar:
            continue
        seen.add(key)
        out.append({
            "id": f"pick-{p.id}", "title": f"{child}: {p.name} (picked, not booked)", "child_name": child,
            "start_date": p.start_date.isoformat(), "end_date": p.end_date.isoformat(),
        })
    return out


def parent_events(family_id: str, profile: dict[str, Any], events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The family calendar's events, then trips and picked camps."""
    return [*events, *_trips(profile), *_picked(family_id, events)]

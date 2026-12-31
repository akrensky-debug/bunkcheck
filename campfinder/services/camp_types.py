"""Day, overnight, or both.

`camps.camp_type` is the camp's main type. The three flags say everything it offers, so a camp that
takes commuters and overnight campers carries two of them and shows up in both kinds of search.
Sessions have no such field, only a name, so a session's kind is read from that.
"""

from __future__ import annotations

import re
from typing import Any

FLAG = {"day": "is_day_camp", "sleepaway": "is_sleepaway", "specialty": "is_specialty"}
_NIGHTS = re.compile(r"\b(overnight|residential|sleepover|sleepaway)\b", re.I)
_DAYS = re.compile(r"\b(day|commuters?)\b", re.I)


def offers(camp: dict[str, Any], kind: str) -> bool:
    """The camp is this type, or also offers it."""
    return camp.get("camp_type") == kind or bool(camp.get(FLAG.get(kind, "")))


def home_every_night(camp: dict[str, Any]) -> bool:
    """A child can go without sleeping there."""
    return camp.get("camp_type") != "sleepaway" or bool(camp.get("is_day_camp"))


def day_or_overnight(camp: dict[str, Any]) -> bool:
    return offers(camp, "sleepaway") and home_every_night(camp)


def is_day_session(camp: dict[str, Any], session: dict[str, Any]) -> bool:
    """This session can be attended from home. A sleepaway camp's session has to say so in its name;
    any other camp's session counts unless its name says it is overnight only."""
    if not home_every_night(camp):
        return False
    name = session.get("name") or ""
    if _DAYS.search(name):
        return True
    return camp.get("camp_type") != "sleepaway" and not _NIGHTS.search(name)

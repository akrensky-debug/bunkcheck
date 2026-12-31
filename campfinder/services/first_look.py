"""The first look at a summer: a town and some ages in, real camps for each week out.

What the home page shows before anyone has an account. Nothing is saved and nothing about a family
is read. It uses the same search and ranking as everywhere else, so no camp can pay into it.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from campfinder.database import get_supabase
from campfinder.models.first_look import FirstLook, LookCamp, LookKid, LookRequest, LookWeek
from campfinder.seed.cities import resolve_location
from campfinder.services.camp_types import is_day_session
from campfinder.services.price import price_label, session_price, session_price_label
from campfinder.services.search import search_camps
from campfinder.services.season import planning_year

WEEKS = 8
RADIUS_MILES = 25.0
# Each week a kid has already had a camp moves it down that week's list by this many places, so
# eight weeks aren't one camp.
REPEAT = 3
# Shorter than this isn't a week of camp. Four days still is: July 4 falls in one of them.
MIN_DAYS = 4


def summer_mondays(year: int) -> list[date]:
    """Eight Mondays from the first one on or after June 24, when schools around here are out."""
    start = date(year, 6, 24)
    start += timedelta(days=-start.weekday() % 7)
    return [start + timedelta(weeks=i) for i in range(WEEKS)]


def _day(v: Any) -> date:
    return v if isinstance(v, date) else date.fromisoformat(str(v)[:10])


def _runs(camp: dict[str, Any], monday: date) -> dict[str, Any] | None:
    """The camp's one-week session in this week, or None. Longer sessions are left to the planner:
    half of one isn't a week you can sign up for."""
    for s in camp["sessions"]:
        if not is_day_session(camp, s):
            continue
        first, last = _day(s["start_date"]), _day(s["end_date"])
        if monday <= first and last <= monday + timedelta(days=6) and (last - first).days + 1 >= MIN_DAYS:
            return s
    return None


def _fits(camp: dict[str, Any], age: int | None) -> bool:
    low, high = camp.get("age_min"), camp.get("age_max")
    return age is None or ((low is None or age >= low) and (high is None or age <= high))


def _camp(camp: dict[str, Any], session: dict[str, Any]) -> LookCamp:
    price, weeks = session_price(session, camp)
    return LookCamp(
        camp_id=camp["id"], slug=camp.get("slug"), name=camp["name"], city=camp["city"], state=camp["state"],
        price=price, price_label=session_price_label(price, weeks) or price_label(camp),
        start_date=_day(session["start_date"]), end_date=_day(session["end_date"]),
        updated=_day(camp["last_updated_date"]) if camp.get("last_updated_date") else None,
    )


async def first_look(req: LookRequest) -> FirstLook:
    place = resolve_location(req.location)
    year = planning_year()
    mondays = summer_mondays(year)
    if place is None:
        return FirstLook(location=req.location, location_found=False, season=year)

    camps = await search_camps(get_supabase(), location=place[0], radius_miles=RADIUS_MILES, day_only=True, limit=1000)
    # Camps with nothing posted for this summer: the ones an open week can still hope for.
    waiting = [c for c in camps if not any(_day(s["start_date"]).year >= year for s in c["sessions"])]
    ages: list[int | None] = list(req.ages) or [None]
    used: dict[tuple[int, str], int] = {}
    weeks = []
    for monday in mondays:
        running = [(c, s) for c in camps if (s := _runs(c, monday))]
        last_year = monday - timedelta(weeks=52)
        cells: list[LookKid] = []
        for k, age in enumerate(ages):
            mine = [r for r in running if _fits(r[0], age)]
            siblings = {str(cell.camp.camp_id) for cell in cells if cell.camp}
            if mine:
                # One drop-off beats two. A posted price beats none, since the page says what weeks
                # cost. Then the best match this kid hasn't had much of.
                _, (camp, session) = min(enumerate(mine), key=lambda r: (
                    str(r[1][0]["id"]) not in siblings, session_price(r[1][1], r[1][0])[0] is None,
                    r[0] + REPEAT * used.get((k, str(r[1][0]["id"])), 0)))
                used[(k, str(camp["id"]))] = used.get((k, str(camp["id"])), 0) + 1
                cells.append(LookKid(age=age, camp=_camp(camp, session), others=len(mine) - 1))
            else:
                before = [c for c in waiting if _fits(c, age) and _runs(c, last_year)]
                cells.append(LookKid(age=age, ran_last_year=len(before)))
        weeks.append(LookWeek(week_of=monday, kids=cells))

    shown = [cell.camp.updated for w in weeks for cell in w.kids if cell.camp and cell.camp.updated]
    return FirstLook(
        location=place[0], location_found=True, season=year, camps_nearby=len(camps), weeks=weeks,
        updated_from=min(shown, default=None), updated_to=max(shown, default=None),
    )

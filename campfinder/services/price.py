"""What a camp charges per week, and how to say it on a card.

A budget is per week, so only a weekly figure can be checked against it: `price_per_week`,
or the low end of a range the camp quotes per week. A price per session, per summer, or
with no unit is real but can't be compared, so search treats it as "no weekly price posted".
A camp that lists $0 is free, whatever the unit, and fits every budget.

Prices come from scraped listings, so nothing here trusts the row: text, negatives, NaN and
a swapped range all read as "not posted" or get put in order, never raise.
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any

NOT_POSTED = "Price not posted"
ON_REQUEST = "Rates on request"  # the camp's stated policy: it gives rates when a family asks
FREE = "Free"
_WEEK = {"week", "weekly", "per week", "wk", "/week", "/wk"}


def as_price(v: Any) -> float | None:
    """A usable price, or None. Supabase sends numeric columns as strings ("450.00")."""
    if v is None or isinstance(v, bool):
        return None
    try:
        n = float(str(v).replace("$", "").replace(",", "").strip())
    except ValueError:
        return None
    return n if math.isfinite(n) and n >= 0 else None


def _unit(camp: dict[str, Any]) -> str | None:
    u = str(camp.get("price_per") or "").strip().lower()
    return "week" if u in _WEEK else (u or None)


def _range(camp: dict[str, Any]) -> tuple[float | None, float | None]:
    lo, hi = as_price(camp.get("price_min")), as_price(camp.get("price_max"))
    if lo is not None and hi is not None and lo > hi:
        lo, hi = hi, lo
    return lo, hi


def weekly_price(camp: dict[str, Any]) -> float | None:
    """The lowest weekly price on file, or None when the camp hasn't posted one per week."""
    ppw = as_price(camp.get("price_per_week"))
    if ppw is not None:
        return ppw
    lo, hi = _range(camp)
    if lo == 0 and hi in (None, 0):
        return 0.0  # free, whatever the unit
    if _unit(camp) == "week":
        return lo if lo is not None else hi  # "up to $X a week" still fits a budget of $X
    return None


def _money(v: float) -> str:
    return f"${v:,.0f}"


def price_label(camp: dict[str, Any]) -> str:
    """The price as a parent should read it: '$350/week', '$900 to $1,200 per session', 'Free', 'Rates on request',
    'Price not posted'."""
    if weekly_price(camp) == 0:
        return FREE
    ppw = as_price(camp.get("price_per_week"))
    if ppw is not None:
        return f"{_money(ppw)}/week"
    lo, hi = _range(camp)
    if lo is None and hi is None:
        return ON_REQUEST if camp.get("price_on_request") is True else NOT_POSTED
    if lo is None:
        amount = f"up to {_money(hi)}"
    elif hi is None or hi == lo:
        amount = _money(lo)
    else:
        amount = f"{_money(lo)} to {_money(hi)}"
    unit = _unit(camp)
    if unit == "week":
        return f"{amount}/week"
    return f"{amount} per {unit}" if unit else f"{amount} (weekly price not posted)"


# ---------------------------------------------------------------------------
# A session: one price for however many weeks it runs
# ---------------------------------------------------------------------------

def session_weeks(start: date | None, end: date | None) -> int:
    """How many weeks a session runs, counting each Monday-to-Friday week it has a weekday in.
    Jun 21 to Jul 2 is 2; Tuesday Jul 6 to Friday Jul 16 is 2; no dates is 1."""
    if not start or not end or end < start:
        return 1
    weeks = set()
    day = start
    while day <= end:
        if day.weekday() < 5:
            weeks.add(day - timedelta(days=day.weekday()))
        day += timedelta(days=1)
    return max(len(weeks), 1)


def session_price(session: dict[str, Any] | None, camp: dict[str, Any]) -> tuple[float | None, int]:
    """What a pick costs, and for how many weeks: the session's own price when it has one, else
    the camp's weekly price for one week. A session price is never divided into a weekly one."""
    weeks = session_weeks(_day((session or {}).get("start_date")), _day((session or {}).get("end_date")))
    price = as_price((session or {}).get("price"))
    if price is not None:
        return price, weeks
    return weekly_price(camp), 1


def session_price_label(price: float | None, weeks: int) -> str | None:
    """'$1,375 for 2 weeks', '$350/week', 'Free', or None when there's no price to show."""
    if price is None:
        return None
    if price == 0:
        return FREE
    return f"{_money(price)} for {weeks} weeks" if weeks > 1 else f"{_money(price)}/week"


def _day(v: Any) -> date | None:
    try:
        return v if isinstance(v, date) else date.fromisoformat(str(v)[:10]) if v else None
    except ValueError:
        return None

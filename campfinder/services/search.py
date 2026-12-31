"""
Core search logic: fetch camps via Supabase REST API, apply geo + attribute
filters in Python, score, and return ranked results.

Rows come a page at a time (services/pages.py), because Supabase stops at 1,000. When the
dataset outgrows this, replace the full-table fetch with a PostGIS RPC function
(see services/geo.py for the SQL to add).
"""

from __future__ import annotations

from typing import Any

from supabase import Client

from campfinder.database import get_supabase
from campfinder.models.camp import CampSearchResult
from campfinder.models.search import SearchRequest, SearchResponse
from campfinder.seed.cities import resolve_location
from campfinder.services.camp_types import day_or_overnight, home_every_night, offers
from campfinder.services.camps import camp_url, listing_fact
from campfinder.services.geo import geocode_location, haversine_miles
from campfinder.services.pages import every_row, rows_for
from campfinder.services.price import as_price, day_prices, price_label, weekly_price
from campfinder.services.ranking import score_camp
from campfinder.services.season import is_last_season


async def search_camps(
    client: Client,
    *,
    location: str,
    radius_miles: float = 30.0,
    age: int | None = None,
    camp_type: str | None = None,
    day_only: bool = False,
    categories: list[str] | None = None,
    weeks: list[str] | None = None,
    max_price_per_week: float | None = None,
    requires_transport: bool = False,
    requires_extended_care: bool = False,
    requires_meals: bool = False,
    requires_financial_aid: bool = False,
    requires_accreditation: bool = False,
    limit: int = 10,
    sort: str = "best_match",
) -> list[dict[str, Any]]:
    """
    Search camps filtered by location radius and optional attributes.
    Geo filtering is performed in Python using the city coordinate lookup.
    """
    coords = geocode_location(location)
    if coords is None:
        return []
    ref_lat, ref_lng = coords

    def active() -> Any:
        """Every active camp, less what the server can rule out."""
        query = client.table("camps").select("*").eq("is_active", True)
        if requires_transport:
            query = query.eq("transportation", True)
        if requires_extended_care:
            query = query.eq("extended_care", True)
        if requires_meals:
            query = query.eq("meals_included", True)
        if requires_financial_aid:
            query = query.eq("financial_aid", True)
        if requires_accreditation:
            query = query.eq("aca_accredited", True)
        return query

    # Someone looking for day camp sees, and budgets by, what the day places cost.
    by_day = camp_type == "day" or (day_only and camp_type != "sleepaway")

    def over_budget(camp: dict[str, Any]) -> bool:
        weekly = weekly_price(camp)
        return max_price_per_week is not None and weekly is not None and weekly > max_price_per_week

    fits: list[tuple[dict[str, Any], float]] = []

    for camp in every_row(active):
        # --- Type filter --- a camp with day and overnight places counts as both
        if camp_type and not offers(camp, camp_type):
            continue
        if day_only and not camp_type and not home_every_night(camp):
            continue

        # --- Geo filter ---
        camp_coords = geocode_location(f"{camp['city']}, {camp['state']}")
        if camp_coords is None:
            continue
        distance = haversine_miles(ref_lat, ref_lng, camp_coords[0], camp_coords[1])
        if distance > radius_miles:
            continue

        # --- Age filter ---
        if age is not None:
            mn, mx = camp.get("age_min"), camp.get("age_max")
            if mn is not None and age < mn:
                continue
            if mx is not None and age > mx:
                continue

        # --- Price filter ---
        # Over budget is out. No weekly price posted stays in, ranked after every priced match
        # and labelled on the card, so a parent never reads it as "under budget".
        # A camp with day and overnight places waits: its day price comes from its sessions.
        waits = by_day and day_or_overnight(camp)
        if not waits and over_budget(camp):
            continue

        # --- Category filter ---
        if categories:
            camp_cats = [c.lower() for c in (camp.get("primary_categories") or [])]
            if not any(cat.lower() in camp_cats for cat in categories):
                continue

        fits.append((camp, distance))

    # Sessions only for the camps that fit, so a search reads a few hundred rows, not every one.
    sessions: dict[str, list[dict[str, Any]]] = {}
    for s in rows_for(client, "sessions", "camp_id", [str(c["id"]) for c, _ in fits]):
        sessions.setdefault(str(s["camp_id"]), []).append(s)

    results: list[dict[str, Any]] = []
    for camp, distance in fits:
        camp_sessions = sorted(sessions.get(str(camp["id"]), []), key=lambda s: str(s["start_date"]))
        if by_day and day_or_overnight(camp):
            camp = {**camp, **(day_prices(camp, camp_sessions) or {})}
            if over_budget(camp):
                continue
        score, reasons = score_camp(
            camp,
            camp_sessions,
            age=age,
            requested_weeks=weeks,
            categories=categories,
            distance_miles=distance,
            max_price_per_week=max_price_per_week,
        )

        camp["distance_miles"] = round(distance, 2)
        camp["match_score"] = round(score, 4)
        camp["match_reasons"] = reasons
        camp["sessions"] = camp_sessions
        camp["detail_url"] = camp_url(camp)
        results.append(camp)

    # Sort. With a budget, camps with no weekly price come after every camp known to fit it.
    def unpriced(c: dict[str, Any]) -> bool:
        return max_price_per_week is not None and weekly_price(c) is None

    if sort == "best_match":
        results.sort(key=lambda c: (unpriced(c), -c["match_score"]))
    elif sort == "distance":
        # A camp in the searched town is 0 miles away: test for None, not falsy, or it sorts last.
        results.sort(key=lambda c: (unpriced(c), 9999 if c.get("distance_miles") is None else c["distance_miles"]))
    elif sort == "price":
        results.sort(key=lambda c: (weekly_price(c) is None, weekly_price(c) or 0))

    return results[:limit]


async def run_search(req: SearchRequest) -> SearchResponse:
    """Search, rank and shape the results. What the API, the agent and the MCP server call."""
    camps = await search_camps(
        get_supabase(),
        location=req.location,
        radius_miles=req.radius_miles,
        age=req.age,
        camp_type=req.camp_type,
        day_only=req.day_only,
        categories=req.categories,
        weeks=req.weeks,
        max_price_per_week=req.max_price_per_week,
        requires_transport=req.requires_transport,
        requires_extended_care=req.requires_extended_care,
        requires_meals=req.requires_meals,
        requires_financial_aid=req.requires_financial_aid,
        requires_accreditation=req.requires_accreditation,
        limit=req.limit,
        sort=req.sort,
    )
    results = [to_search_result(c) for c in camps]
    place = resolve_location(req.location)
    return SearchResponse(results=results, total=len(results), location=place[0] if place else req.location,
                          location_found=place is not None, radius_miles=req.radius_miles)


def to_search_result(camp: dict[str, Any]) -> CampSearchResult:
    return CampSearchResult(
        id=camp["id"],
        slug=camp.get("slug"),
        name=camp["name"],
        city=camp["city"],
        state=camp["state"],
        camp_type=camp["camp_type"],
        is_day_camp=camp.get("is_day_camp") or False,
        is_sleepaway=camp.get("is_sleepaway") or False,
        is_specialty=camp.get("is_specialty") or False,
        primary_categories=list(camp.get("primary_categories") or []),
        age_min=camp.get("age_min"),
        age_max=camp.get("age_max"),
        price_per_week=as_price(camp.get("price_per_week")),
        price_min=as_price(camp.get("price_min")),
        price_max=as_price(camp.get("price_max")),
        weekly_price=weekly_price(camp),
        price_label=price_label(camp),
        transportation=listing_fact(camp.get("transportation")),
        extended_care=listing_fact(camp.get("extended_care")),
        meals_included=listing_fact(camp.get("meals_included")),
        financial_aid=listing_fact(camp.get("financial_aid")),
        aca_accredited=camp.get("aca_accredited"),
        verification_status=camp.get("verification_status", "unverified"),
        last_updated_date=camp.get("last_updated_date"),
        season_year=camp.get("season_year"),
        last_season=is_last_season(camp.get("season_year")),
        description_short=camp.get("description_short"),
        hero_image_url=camp.get("hero_image_url"),
        distance_miles=camp.get("distance_miles"),
        match_score=camp.get("match_score"),
        match_reasons=camp.get("match_reasons", []),
        detail_url=camp.get("detail_url"),
    )

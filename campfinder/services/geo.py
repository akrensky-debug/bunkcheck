"""Geographic utilities: distance calculation and city geocoding."""

from __future__ import annotations

import math
from typing import Any

from campfinder.seed.cities import CITY_COORDS, parse_location_string

# How far "near me" reaches for a town we know. Search itself looks 30 miles around that town.
NEAREST_PLACE_MILES = 25.0


def haversine_miles(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """
    Compute the great-circle distance between two (lat, lng) points in miles.
    Uses the Haversine formula.
    """
    R = 3958.8  # Earth radius in miles
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def geocode_location(location_str: str) -> tuple[float, float] | None:
    """
    Convert a human-readable location string to (lat, lng).
    Supports 'City, ST' format using the built-in city lookup table.
    Returns None if the location cannot be resolved.
    """
    return parse_location_string(location_str)


def camp_point(camp: dict[str, Any]) -> tuple[float, float, bool] | None:
    """(lat, lng, exact) for a camp: its street address when we could place it, else its town's
    center with exact False. None when we know neither. Every camp distance on the site uses this."""
    if camp.get("lat") is not None and camp.get("lng") is not None:
        return float(camp["lat"]), float(camp["lng"]), True
    town = geocode_location(f"{camp['city']}, {camp['state']}")
    return (*town, False) if town else None


def miles_to_camp(lat: float, lng: float, camp: dict[str, Any]) -> float | None:
    """Straight line miles from a point to a camp, or None when we can't place the camp."""
    point = camp_point(camp)
    return haversine_miles(lat, lng, point[0], point[1]) if point else None


def nearest_place(lat: float, lng: float, max_miles: float = NEAREST_PLACE_MILES) -> str | None:
    """The town we know closest to a point, as 'City, ST', or None if none is within max_miles.

    "Near me" on camp search sends the browser's position here once and searches the town that
    comes back, so the coordinates are never stored and the search link stays shareable.
    """
    best: tuple[float, str, str] | None = None
    for (city, state), (clat, clng) in CITY_COORDS.items():
        d = haversine_miles(lat, lng, clat, clng)
        if best is None or d < best[0]:
            best = (d, city, state)
    if best is None or best[0] > max_miles:
        return None
    return f"{' '.join(w.capitalize() for w in best[1].split())}, {best[2]}"


def build_postgis_distance_filter(lat: float, lng: float, radius_miles: float) -> str:
    """
    Return the ST_DWithin predicate fragment for use in raw SQL queries.
    Distance is converted from miles to meters (PostGIS geography uses meters).
    """
    meters = radius_miles * 1609.344
    return (
        f"ST_DWithin(location, ST_MakePoint({lng}, {lat})::geography, {meters})"
    )


def postgis_distance_expr(lat: float, lng: float) -> str:
    """
    Return a SQL expression that computes the distance in meters from a fixed point.
    Divide the result by 1609.344 in the caller to get miles.
    """
    return f"ST_Distance(location, ST_MakePoint({lng}, {lat})::geography)"

"""GET /api/v1/camps/{camp id or slug} — Full camp detail with trust summary."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response

from campfinder.models.camp import CampAddress, CampDetail, CampDistance
from campfinder.services.camps import distance_to_camp, get_camp_detail
from campfinder.services.sitemap import camp_addresses

router = APIRouter()


@router.get("/camps/{camp_ref}", response_model=CampDetail, summary="Get camp detail")
async def get_camp(camp_ref: str) -> CampDetail:
    """Return the full camp record with sessions and trust summary. camp_ref is the camp's id or slug."""
    return get_camp_detail(camp_ref)


@router.get("/camps/{camp_ref}/distance", response_model=CampDistance, summary="How far a camp is from a town")
async def get_distance(camp_ref: str, town: str = Query(max_length=80)) -> CampDistance:
    """Straight line miles from a town ('Providence, RI') to the camp. Takes a town, never a person's position."""
    return distance_to_camp(camp_ref, town)


@router.get("/sitemap/camps", response_model=list[CampAddress], summary="Every camp's address, for the sitemap")
def sitemap_camps(response: Response) -> list[dict]:
    response.headers["Cache-Control"] = "public, max-age=600"
    return camp_addresses()

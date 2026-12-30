"""POST /api/v1/plan — Week-by-week summer camp plan builder."""

from __future__ import annotations

from fastapi import APIRouter

from campfinder.models.first_look import FirstLook, LookRequest
from campfinder.models.plan import PlanRequest, PlanResponse
from campfinder.services import first_look, plan

router = APIRouter()


@router.post("/plan", response_model=PlanResponse, summary="Build summer plan")
async def build_summer_plan(req: PlanRequest) -> PlanResponse:
    """
    Build a week-by-week summer plan from a list of (camp_id, session_id) pairs.
    Returns coverage status for each week, gaps, overlaps, and total cost.
    """
    return plan.build_summer_plan(req)


@router.post("/summer/first-look", response_model=FirstLook, summary="Eight weeks of real camps near a town")
async def summer_first_look(req: LookRequest) -> FirstLook:
    """A town and the kids' ages in, a camp for each week out. A POST, so neither ends up in request
    logs; nothing is stored."""
    return await first_look.first_look(req)

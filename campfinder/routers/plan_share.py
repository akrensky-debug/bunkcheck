"""Share the summer plan with friends: one read-only link per family (docs/summer-board.md)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Response

from campfinder.auth import family_access, required_user
from campfinder.household.service import actor_for, audit
from campfinder.models.plan_share import PlanShare, PlanShareCreate, PlanShareCreated, SharedPlan
from campfinder.services import plan_share as service

router = APIRouter()


@router.get("/families/{family_id}/plan-share", response_model=PlanShare | None, summary="The family's live friend link, if any")
async def current(family_id: UUID, user_id: str = Depends(required_user)) -> PlanShare | None:
    family_access(family_id, user_id, require_account=True)
    return service.current(str(family_id))


@router.post("/families/{family_id}/plan-share", response_model=PlanShareCreated, status_code=201,
             summary="Make a friend link (the one before it stops working)")
async def create(family_id: UUID, body: PlanShareCreate, user_id: str = Depends(required_user)) -> PlanShareCreated:
    access = family_access(family_id, user_id, require_account=True)
    made = service.create(str(family_id), body.show_names)
    audit(actor_for(access), "plan_shared", "plan", None, {"show_names": body.show_names})
    return made


@router.delete("/families/{family_id}/plan-share", status_code=204, summary="Turn the friend link off")
async def turn_off(family_id: UUID, user_id: str = Depends(required_user)) -> Response:
    access = family_access(family_id, user_id, require_account=True)
    if service.turn_off(str(family_id)):
        audit(actor_for(access), "plan_share_withdrawn", "plan")
    return Response(status_code=204)


@router.get("/plans/{token}", response_model=SharedPlan, summary="Open a shared summer plan (friend's view)")
async def open_plan(token: str, response: Response) -> SharedPlan:
    response.headers["Cache-Control"] = "private, no-store"
    return service.open_plan(token)

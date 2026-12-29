"""The review link in the re-read's email: see a found registration date, then put it on the
calendar or mark it wrong. The link itself is the permission (192 bits, 21 days)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from campfinder.watch import service

router = APIRouter()


class Decision(BaseModel):
    by: str = Field(min_length=2, max_length=80, description="Who checked it, for the change log")


def _finding(token: str) -> dict:
    f = service.by_token(token)
    if f is None:
        raise HTTPException(status_code=404, detail="This link isn't one of ours, or it has expired.")
    return f


@router.get("/registration-findings/{token}", summary="A date the re-read found (changes nothing)")
async def view(token: str) -> dict:
    return service.view(_finding(token))


@router.post("/registration-findings/{token}/apply", summary="Put the date on the calendar")
async def apply(token: str, req: Decision) -> dict:
    return service.apply(_finding(token), req.by.strip())


@router.post("/registration-findings/{token}/reject", summary="The date is wrong: leave the calendar as it is")
async def reject(token: str, req: Decision) -> dict:
    return service.reject(_finding(token), req.by.strip())

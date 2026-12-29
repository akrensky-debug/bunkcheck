"""
Public registration alerts: a parent leaves an email on a camp's page, no account.
Not on the MCP server or the Activity API: this is a parent's address, used only to email them.
"""

from __future__ import annotations

import hmac
import os
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from campfinder.alerts import hearts, service

router = APIRouter()


class AlertSignup(BaseModel):
    email: str = Field(max_length=254)
    session_id: UUID | None = None


@router.post("/camps/{camp_id}/registration/alerts", status_code=202,
             summary="Email me when registration opens (sends a confirm link first)")
async def sign_up(camp_id: UUID, req: AlertSignup) -> dict:
    try:
        await service.sign_up(str(camp_id), str(req.session_id) if req.session_id else None, req.email)
    except service.AlertError as e:
        raise HTTPException(status_code=422, detail=str(e))
    # The same answer whether the address was new, pending or already signed up.
    return {"status": "check_email"}


@router.get("/registration-alerts/{token}", summary="An alert's camp and status (changes nothing)")
async def view(token: str) -> dict:
    return service.view(token)


@router.post("/registration-alerts/{token}/confirm", summary="Confirm the address and start alerts")
async def confirm(token: str) -> dict:
    return service.confirm(token)


@router.post("/registration-alerts/{token}/stop", summary="Stop alerts for this camp")
async def stop(token: str) -> dict:
    return service.stop(token)


# Hearts: one tap with the key a confirmed browser holds (alerts/hearts.py). The key goes in a
# header, never the URL, so it stays out of logs and history.

@router.get("/hearts", summary="The camps this device has hearted")
async def list_hearts(x_heart_key: str | None = Header(default=None)) -> dict:
    return hearts.hearts(x_heart_key)


@router.put("/hearts/{camp_id}", summary="Heart a camp: email when its registration date is posted and opens")
async def add_heart(camp_id: UUID, x_heart_key: str | None = Header(default=None)) -> dict:
    return hearts.heart(x_heart_key, str(camp_id))


@router.delete("/hearts/{camp_id}", summary="Un-heart a camp: stop its emails")
async def remove_heart(camp_id: UUID, x_heart_key: str | None = Header(default=None)) -> dict:
    return hearts.unheart(x_heart_key, str(camp_id))


@router.post("/internal/registration-alerts/run", summary="Cron (hourly): send due registration alerts")
async def run(dry_run: bool = False, at: datetime | None = None,
              x_cron_secret: str | None = Header(default=None)) -> dict:
    secret = os.environ.get("BOOKING_CRON_SECRET", "")
    if not secret or not x_cron_secret or not hmac.compare_digest(secret, x_cron_secret):
        raise HTTPException(status_code=404, detail="Not found")
    return await service.run(at, dry_run)

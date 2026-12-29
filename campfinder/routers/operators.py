"""
Camp operators and analytics: submissions, the claim flow, and client analytics events.

Parent lead capture (the search email gate and the "request info" form) was removed in Phase 1:
we don't sell parent contacts to camps. A parent's question to a camp now goes through
inquiries (routers/inquiries.py, docs/inquiries.md), where contact details reach the camp
only if the parent chooses to share them.

POST /api/v1/submissions        — operator self-submits new camp
POST /api/v1/claims             — operator starts a claim (services/claims.py)
GET  /api/v1/claims/verify      — operator completes it with the code
POST /api/v1/events             — client-side analytics event
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field, ValidationError

from campfinder.client_ip import client_ip, rate_key
from campfinder.database import get_supabase
from campfinder.limits import SlidingWindow
from campfinder.models.operator import ClaimInitiate, CampSubmissionCreate, CampSubmissionResponse
from campfinder.services import claims

router = APIRouter()

# Both routes take anonymous writes, so each caller gets a ceiling (docs/security.md, open forms).
# Callers with no readable address share one bucket: the limit fails closed, not open.
# A camp lists itself once; 10 an hour leaves room for typos and a few sister camps.
submissions_per_ip = SlidingWindow(10, 3600)
# The site fires a few events per page (frontend/lib/analytics.ts), fire and forget, so a refused
# event costs a parent nothing. 120 in ten minutes is a page every 15 seconds, all ten minutes.
events_per_ip = SlidingWindow(120, 600)
MAX_EVENT_BYTES = 4_096  # a real event is under 1 KB; the longest carries one outbound URL


# ── Operator: camp submission ──────────────────────────────────────────────

@router.post("/submissions", response_model=CampSubmissionResponse, summary="Submit a camp listing")
async def submit_camp(body: CampSubmissionCreate, request: Request) -> CampSubmissionResponse:
    """
    Camp operators self-submit their listing.
    Creates a pending review entry. Team reviews before importing to camps table.
    """
    if not submissions_per_ip.hit(rate_key(client_ip(request)) or "unknown"):
        raise HTTPException(status_code=429, detail="Too many submissions from here. Try again in an hour.",
                            headers={"Retry-After": "3600"})
    client = get_supabase()
    result = client.table("camp_submissions").insert({
        "name":               body.name,
        "city":               body.city,
        "state":              body.state.upper(),
        "zip":                body.zip,
        "camp_type":          body.camp_type,
        "website_url":        body.website_url,
        "email":              body.email,
        "phone":              body.phone,
        "contact_name":       body.contact_name,
        "contact_role":       body.contact_role,
        "age_min":            body.age_min,
        "age_max":            body.age_max,
        "description":        body.description,
        "primary_categories": body.primary_categories,
        "notes":              body.notes,
        "status":             "pending",
    }).execute()

    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to save submission")
    row = result.data[0]
    return CampSubmissionResponse(id=row["id"], name=row["name"], status=row["status"], created_at=row.get("created_at"))


# ── Operator: claim flow ───────────────────────────────────────────────────

@router.post("/claims", summary="Start a camp claim")
async def initiate_claim(body: ClaimInitiate, request: Request) -> dict[str, str]:
    """Sends a code only to an address the camp published; any other claim waits for a person.
    The answer is the same either way (services/claims.py)."""
    try:
        return await claims.start_claim(body.camp_id, body.email, body.contact_name, body.role,
                                        rate_key(client_ip(request)) or "unknown")
    except claims.ClaimError as e:
        raise HTTPException(status_code=e.status, detail=e.detail)


@router.get("/claims/verify", summary="Complete a camp claim with its code")
async def verify_claim(token: str = Query(..., max_length=200)) -> dict[str, str]:
    try:
        return claims.verify_claim(token)
    except claims.ClaimError as e:
        raise HTTPException(status_code=e.status, detail=e.detail)


# ── Analytics events ───────────────────────────────────────────────────────

class AnalyticsEvent(BaseModel):
    event: str = Field(..., min_length=1, max_length=64)
    session_id: str | None = Field(default=None, max_length=64)
    page: str | None = Field(default=None, max_length=300)
    properties: dict[str, Any] | None = None


@router.post(
    "/events", summary="Track analytics event",
    # The body is read by hand (_read_event), so its size is checked before it is parsed.
    openapi_extra={"requestBody": {"required": True, "content": {"application/json": {
        "schema": AnalyticsEvent.model_json_schema()}}}},
)
async def track_event(request: Request) -> dict[str, str]:
    """Lightweight event store for funnel analytics."""
    if not events_per_ip.hit(rate_key(client_ip(request)) or "unknown"):
        raise HTTPException(status_code=429, detail="Too many events from here.", headers={"Retry-After": "600"})
    body = _read_event(await request.body())

    get_supabase().table("analytics_events").insert({
        "event":      body.event,
        "session_id": body.session_id,
        "page":       body.page,
        "properties": body.properties,
    }).execute()

    return {"ok": "1"}


def _read_event(raw: bytes) -> AnalyticsEvent:
    if len(raw) > MAX_EVENT_BYTES:
        raise HTTPException(status_code=413, detail=f"An event is at most {MAX_EVENT_BYTES} bytes.")
    try:
        return AnalyticsEvent.model_validate(json.loads(raw))
    except (ValueError, ValidationError):
        raise HTTPException(status_code=422, detail="Send an event name, and properties as an object.") from None

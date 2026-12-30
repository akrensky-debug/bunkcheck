"""The camp owner's side of a listing confirmation email. No sign-in: the link is the key."""

from __future__ import annotations

import hmac
import json
import os
from typing import Any, Literal

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError

from campfinder.database import get_supabase
from campfinder.owners import batch, inbound, season, service, updates

router = APIRouter()

GONE = "This link has expired or was already used. Reply to the email and a person will help."


class ConfirmationView(BaseModel):
    camp_name: str
    city: str | None = None
    snapshot: dict[str, Any] = Field(description="The listing as it is now, which is what a yes confirms")
    changed_since_sent: bool
    version: str = Field(description="Send it back with the answer, so a yes counts only for what was on screen")


class Answer(BaseModel):
    answer: Literal["confirm", "remove"]
    version: str | None = Field(default=None, max_length=64)


class AnswerResult(BaseModel):
    outcome: Literal["confirmed", "removed", "changed"]
    camp_name: str


@router.get("/owners/confirm/{token}", response_model=ConfirmationView, summary="What a confirmation link shows")
async def view_confirmation(token: str) -> ConfirmationView:
    """Opening the link changes nothing (mail scanners open links on their own)."""
    pending = service.look_up(token)
    if pending is None:
        raise HTTPException(status_code=404, detail=GONE)
    return ConfirmationView(camp_name=pending.camp_name, city=pending.city, snapshot=pending.snapshot,
                            changed_since_sent=pending.changed_since_sent, version=pending.version)


@router.post("/owners/confirm/{token}", response_model=AnswerResult, summary="The owner's answer")
async def answer_confirmation(token: str, body: Answer) -> AnswerResult:
    outcome, name = await service.respond(token, body.answer, body.version)
    if outcome == "invalid" or name is None:
        raise HTTPException(status_code=404, detail=GONE)
    return AnswerResult(outcome=outcome, camp_name=name)


class SuggestedSession(BaseModel):
    name: str | None = None
    start_date: str
    end_date: str
    was_start: str
    was_end: str
    note: str | None = None


class UpdateView(BaseModel):
    camp_name: str
    city: str | None = None
    season_year: int = Field(description="The season the owner is asked about")
    shown_season: int | None = Field(default=None, description="The season the facts shown are from")
    snapshot: dict[str, Any]
    suggested: list[SuggestedSession] = Field(description="Last season's sessions moved to this season, same weekdays")
    price_per_week: float | None = None
    registration: str | None = Field(default=None, description="The registration day parents see now, if checked")


class UpdateResult(BaseModel):
    camp_name: str
    changes: list[dict[str, Any]]
    sessions_now: list[str]
    price_now: str | None = None
    registration_now: str | None = None
    camp_verified: bool
    not_set: list[str]
    held: list[str]
    skipped: list[str]


@router.get("/owners/update/{token}", response_model=UpdateView, summary="What a season update link shows")
async def view_update(token: str) -> UpdateView:
    """Opening the link changes nothing (mail scanners open links on their own)."""
    v = season.look_up(token)
    if v is None:
        raise HTTPException(status_code=404, detail=GONE)
    return UpdateView(
        camp_name=v.camp_name, city=v.city, season_year=v.season_year, shown_season=v.shown_season,
        snapshot=v.snapshot, price_per_week=float(v.price_per_week) if v.price_per_week is not None else None,
        registration=v.registration,
        suggested=[SuggestedSession(name=s.name, start_date=s.start_date.isoformat(), end_date=s.end_date.isoformat(),
                                    was_start=s.was_start.isoformat(), was_end=s.was_end.isoformat(), note=s.note)
                   for s in v.suggested])


@router.post("/owners/update/{token}", response_model=UpdateResult, summary="The owner's season facts")
async def answer_update(token: str, body: season.SeasonFacts) -> UpdateResult:
    """The season is the link's, whatever the body says. 422 with the reason if a fact doesn't
    check out (nothing is changed); 404 if the link expired or was used."""
    try:
        done = await season.answer(token, body)
    except service.ConfirmationError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    if done is None:
        raise HTTPException(status_code=404, detail=GONE)
    name, applied = done
    return UpdateResult(camp_name=name, **applied.as_dict())


class InboundEmail(BaseModel):
    """An owner's email, as the mail provider's inbound hook hands it over."""
    from_email: str
    text: str = Field(max_length=200_000)
    subject: str | None = None
    message_id: str | None = None
    sender_verified: bool = False   # the provider checked SPF/DKIM and they passed


class Received(BaseModel):
    id: str
    status: str


@router.post("/internal/owner-mail", response_model=Received, include_in_schema=False)
async def owner_mail(request: Request, x_inbound_secret: str | None = Header(default=None)) -> Received:
    """Listing updates by email. 404 unless OWNER_INBOUND_SECRET is set and matches, checked before the body,
    so a stranger can't tell the endpoint exists."""
    secret = os.environ.get("OWNER_INBOUND_SECRET", "")
    if not secret or not x_inbound_secret or not hmac.compare_digest(secret, x_inbound_secret):
        raise HTTPException(status_code=404, detail="Not found")
    try:
        body = InboundEmail.model_validate(await request.json())
    except (ValueError, ValidationError) as e:
        raise HTTPException(status_code=422, detail="Expected from_email and text") from e
    row = await updates.receive(body.from_email, body.text, subject=body.subject, message_id=body.message_id,
                                sender_verified=body.sender_verified)
    return Received(id=str(row["id"]), status=row["status"])


@router.post("/internal/resend-inbound", include_in_schema=False)
async def resend_inbound(request: Request) -> dict[str, Any]:
    """Owners' replies, from Resend's email.received webhook: forwarded to OWNER_FORWARD_TO.
    404 unless RESEND_WEBHOOK_SECRET is set and the Svix signature matches."""
    body = await request.body()
    h = request.headers
    if not inbound.verify(os.environ.get("RESEND_WEBHOOK_SECRET", ""), h.get("svix-id"), h.get("svix-timestamp"),
                          h.get("svix-signature"), body):
        raise HTTPException(status_code=404, detail="Not found")
    try:
        event = json.loads(body)
    except ValueError as e:
        raise HTTPException(status_code=422, detail="Expected a JSON event") from e
    return await inbound.handle(event)


# ---------------------------------------------------------------------------
# Reviewing an owner's email from the link in the forwarded copy
# ---------------------------------------------------------------------------

REVIEW_GONE = "This review link has expired. Use `python -m campfinder.owners inbox` to find the email."


class ReviewView(BaseModel):
    camp_name: str | None = None
    from_email: str
    subject: str | None = None
    received_at: str | None = None
    body: str
    status: str
    reason: str | None = Field(default=None, description="Why a person should read it, if the reader said so")
    lines: list[str] = Field(description="What applying would change, in plain words")
    can_apply: bool
    handled_by: str | None = None
    handled_at: str | None = None


class ReviewAction(BaseModel):
    action: Literal["apply", "reject"]
    reason: str | None = Field(default=None, max_length=2000, description="Why it was closed, for reject")


def _review_view(msg: dict[str, Any]) -> ReviewView:
    camp = None
    if msg.get("camp_id"):
        rows = get_supabase().table("camps").select("name").eq("id", msg["camp_id"]).execute().data
        camp = rows[0]["name"] if rows else None
    return ReviewView(camp_name=camp, from_email=msg["from_email"], subject=msg.get("subject"),
                      received_at=str(msg["received_at"]) if msg.get("received_at") else None, body=msg.get("body") or "",
                      status=msg["status"], reason=msg.get("reason"),
                      lines=updates.proposal_lines(msg) if msg.get("proposal") else [],
                      can_apply=msg["status"] == "proposed", handled_by=msg.get("handled_by"),
                      handled_at=str(msg["handled_at"]) if msg.get("handled_at") else None)


@router.get("/owners/review/{token}", response_model=ReviewView, include_in_schema=False)
async def view_review(token: str) -> ReviewView:
    """An owner's email and what the reader proposes. Opening it changes nothing (mail scanners
    open links on their own)."""
    msg = updates.by_review_token(token)
    if msg is None:
        raise HTTPException(status_code=404, detail=REVIEW_GONE)
    return _review_view(msg)


@router.post("/owners/review/{token}", response_model=ReviewView, include_in_schema=False)
async def act_on_review(token: str, body: ReviewAction) -> ReviewView:
    """Apply the proposal (the owner is told what changed) or close the email without changes.
    Once only: 409 if it was already handled or the listing moved since it was read."""
    msg = updates.by_review_token(token)
    if msg is None:
        raise HTTPException(status_code=404, detail=REVIEW_GONE)
    try:
        if body.action == "apply":
            await updates.apply(msg["id"], handled_by="review link")
        else:
            updates.reject(msg["id"], handled_by="review link", reason=(body.reason or "").strip() or "Closed from the review link")
    except service.ConfirmationError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    return _review_view(updates.get_message(msg["id"]))


class OutreachRequest(BaseModel):
    by: str = Field(min_length=1, max_length=80, description="Who is sending, for the change log")
    update: bool = Field(default=False, description="The season update email, not the listing email")
    limit: int = Field(default=10, ge=1, le=batch.MAX_PER_CALL)
    send: bool = Field(default=False, description="False: only list who is ready. True: send to camp_ids")
    camp_ids: list[str] = Field(default_factory=list, max_length=batch.MAX_PER_CALL)
    code: str | None = Field(default=None, max_length=40, description="The one-time code Andrew got by email. "
                             "Without it, send only emails him the list and a code")


@router.post("/internal/owners/outreach", include_in_schema=False)
async def owner_outreach(req: OutreachRequest, x_outreach_secret: str | None = Header(default=None)) -> dict[str, Any]:
    """Preview or send a batch of owner emails (owners/batch.py). Its own secret, so the cron key
    can't email camps; off when OWNER_OUTREACH_SECRET is unset. The secret alone never emails a camp:
    that also takes the code Andrew gets for this exact batch (owners/approval.py)."""
    secret = os.environ.get("OWNER_OUTREACH_SECRET", "")
    if not secret or not x_outreach_secret or not hmac.compare_digest(secret, x_outreach_secret):
        raise HTTPException(status_code=401, detail="Not allowed")
    if not req.send:
        return batch.preview(update=req.update, limit=req.limit)
    try:
        return await batch.send(req.camp_ids, by=req.by, update=req.update, code=req.code)
    except batch.BatchError as e:
        raise HTTPException(status_code=e.status, detail=e.detail)

"""Pydantic v2 models for the friend link: a read-only view of the camps on a family's summer plan."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class PlanShareCreate(BaseModel):
    show_names: bool = Field(default=False, description="Show the kids' first names. Off: 'Kid 1', 'Kid 2'.")


class PlanShare(BaseModel):
    """What the family sees about its live link. The link itself is shown once, when it's made."""
    show_names: bool
    expires_at: datetime
    open_count: int = 0
    last_opened_at: datetime | None = None


class PlanShareCreated(BaseModel):
    share: PlanShare
    url: str


class SharedCamp(BaseModel):
    camp_id: UUID
    name: str
    city: str | None = None
    start_date: date
    end_date: date
    dates_posted: bool = Field(description="False when the camp hasn't posted this summer's dates: the week is the family's plan.")
    status: Literal["registered", "waitlisted", "picked"]


class SharedKid(BaseModel):
    label: str
    camps: list[SharedCamp]


class SharedPlan(BaseModel):
    kids: list[SharedKid]
    expires_at: datetime

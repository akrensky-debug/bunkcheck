"""Pydantic v2 models for the home page's first look at a summer."""

from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LookRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    location: str = Field(min_length=1, max_length=80, description="A town, like 'Cranston' or 'Cranston, RI'.")
    ages: list[Annotated[int, Field(ge=2, le=18)]] = Field(default_factory=list, max_length=4, description="One per kid.")


class LookCamp(BaseModel):
    camp_id: UUID
    slug: str | None = None
    name: str
    city: str
    state: str
    price: float | None = Field(default=None, description="This week's price, or None when the camp hasn't posted one.")
    price_label: str = Field(description="'$350/week', or what the camp says instead: 'Rates on request'.")
    start_date: date
    end_date: date
    updated: date | None = Field(default=None, description="When this listing was last updated.")


class LookKid(BaseModel):
    age: int | None = None
    camp: LookCamp | None = Field(default=None, description="None when no camp nearby has posted this week for this age.")
    others: int = Field(default=0, description="How many more camps nearby run this week for this age.")
    ran_last_year: int = Field(default=0, description="For an open week: camps that ran it last summer, new dates not posted.")


class LookWeek(BaseModel):
    week_of: date
    kids: list[LookKid]


class FirstLook(BaseModel):
    location: str
    location_found: bool
    season: int
    camps_nearby: int = 0
    weeks: list[LookWeek] = Field(default_factory=list)
    updated_from: date | None = None
    updated_to: date | None = None

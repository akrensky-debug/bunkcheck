"""Pydantic v2 models for camp submissions and the claim flow."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from typing import Annotated

from pydantic import BaseModel, Field, model_validator


class CampSubmissionCreate(BaseModel):
    # Anyone can post this form, so every field has a ceiling (docs/security.md, open forms).
    # Each is well above anything a real camp writes.
    name: str = Field(..., max_length=200)
    city: str = Field(..., max_length=100)
    state: str = Field(..., min_length=2, max_length=2)
    zip: str | None = Field(default=None, max_length=10)
    camp_type: str | None = Field(default=None, max_length=50)
    website_url: str | None = Field(default=None, max_length=500)
    email: str = Field(..., max_length=254)
    phone: str | None = Field(default=None, max_length=40)
    contact_name: str | None = Field(default=None, max_length=200)
    contact_role: str | None = Field(default=None, max_length=100)
    # The same range the database holds camps to (migration 0072).
    age_min: int | None = Field(default=None, ge=0, le=25)
    age_max: int | None = Field(default=None, ge=0, le=25)
    description: str | None = Field(default=None, max_length=5000)
    primary_categories: list[Annotated[str, Field(max_length=50)]] | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _ages_in_order(self) -> "CampSubmissionCreate":
        if self.age_min is not None and self.age_max is not None and self.age_min > self.age_max:
            raise ValueError("The youngest age is above the oldest")
        return self


class CampSubmissionResponse(BaseModel):
    id: UUID
    name: str
    status: str
    created_at: datetime | None = None


class ClaimInitiate(BaseModel):
    camp_id: str
    email: str
    contact_name: str | None = None
    role: str | None = None


class ClaimVerify(BaseModel):
    token: str

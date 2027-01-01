"""Pydantic v2 models for camp records."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class Fee(BaseModel):
    """A cost beyond tuition, as the camp posts it: a membership, registration fee, deposit, bus,
    extended care or lunch."""

    name: str
    amount: float
    per: Literal["once", "year", "summer", "session", "week", "day", "hour"]
    required: bool = Field(description="True when every camper pays it; false for an add-on.")
    note: str | None = None
    source_url: str | None = Field(default=None, description="The camp page that prints this fee, when it "
                                   "isn't the listing's main fee page.")


class SessionSummary(BaseModel):
    id: UUID
    name: str | None = None
    start_date: str  # ISO date string
    end_date: str
    length_days: int | None = None
    length_weeks: float | None = None
    price: float | None = None
    full_season: bool = False
    availability: str = "unknown"
    spots_total: int | None = None
    spots_available: int | None = Field(
        default=None, description="Spots left. Null means unknown, which is not the same as 0 (full).")
    spots_updated_at: datetime | None = Field(default=None, description="When spots_available was last set.")
    spots_source: str | None = Field(default=None, description="Who set it: owner, team or import.")


class AccreditationSummary(BaseModel):
    status: str  # "confirmed", "not_confirmed"
    source: str | None = None


class TrustSummary(BaseModel):
    verification_status: str
    last_updated: datetime | None = None
    fields_verified: list[str] = Field(default_factory=list)
    fields_unverified: list[str] = Field(default_factory=list)
    fields_missing: list[str] = Field(default_factory=list)
    accreditation: AccreditationSummary
    confirmed_by_camp_at: datetime | None = Field(
        default=None, description="When the camp itself last confirmed this listing; null if it never has.")


class CampLicense(BaseModel):
    """A state youth camp license, read from the state's own register."""

    state: str = Field(description="The state that issued it, e.g. CT.")
    number: str
    expires: date


class MapPoint(BaseModel):
    """Where the camp page's map is centered."""

    lat: float
    lng: float
    exact: bool = Field(description="True for the camp's street address. False for its town's center, when the "
                        "listing has no address we could place: never give that as where the camp is.")


class CampDistance(BaseModel):
    from_town: str = Field(description="The town as we know it: 'Providence, RI'.")
    miles: float = Field(description="Straight line, not driving.")
    exact: bool = Field(description="False when the camp is placed at its town's center.")


class CampDetail(BaseModel):
    """Full camp record returned by GET /camps/{id or slug}."""

    id: UUID
    slug: str | None = Field(default=None, description="Stable address on the site: /camps/<slug>.")
    name: str
    operator_name: str | None = None
    website_url: str | None = None
    registration_url: str | None = None
    email: str | None = None
    phone: str | None = None
    street_address: str | None = None
    city: str
    state: str
    zip: str
    region: str | None = None
    camp_type: str
    is_day_camp: bool = False
    is_sleepaway: bool = False
    is_specialty: bool = False
    primary_categories: list[str] = Field(default_factory=list)
    secondary_categories: list[str] = Field(default_factory=list)
    gender_policy: str | None = None
    age_min: int | None = None
    age_max: int | None = None
    grade_min: int | None = None
    grade_max: int | None = None
    # Who the camp is for, in its own words: ages, or grades when that's all it gives.
    ages_label: str | None = None
    description_short: str | None = None
    description_full: str | None = None
    activities: list[str] = Field(default_factory=list)
    indoor_outdoor: str | None = None
    sports_focus: bool = False
    arts_focus: bool = False
    stem_focus: bool = False
    nature_focus: bool = False
    travel_field_trips: bool = False
    religious_affiliation: str | None = None
    price_min: float | None = None
    price_max: float | None = None
    price_per_week: float | None = None
    price_per: str | None = None
    fees: list[Fee] = Field(default_factory=list, description="Costs beyond tuition, each with its unit and "
                            "whether every camper pays it. Mention required ones when you give a price.")
    day_price_label: str | None = Field(default=None, description="At a camp that takes day and overnight campers, what "
                                        "coming by day costs. price_per_week may be the overnight price: give this one "
                                        "to a family that wants day camp.")
    price_on_request: bool = Field(default=False, description="True when the camp doesn't post tuition and says "
                                   "families should ask for rates. Say so instead of 'price not posted'.")
    license: CampLicense | None = Field(default=None, description="The camp's current state youth camp license. None "
                                        "means we haven't matched one, not that the camp is unlicensed: some camps are "
                                        "exempt and some states publish no list. Never call a camp unlicensed.")
    deposit_required: bool | None = None
    # Yes/no facts a listing often leaves out: None means the listing doesn't say, which is not a no.
    financial_aid: bool | None = None
    extended_care: bool | None = None
    transportation: bool | None = None
    meals_included: bool | None = None
    refund_policy_summary: str | None = None
    special_needs_notes: str | None = None
    medical_support_notes: str | None = None
    swim_waterfront_notes: str | None = None
    aca_accredited: bool | None = None
    aca_source_url: str | None = None
    verification_status: str
    last_reviewed_date: datetime | None = None
    last_updated_date: datetime | None = None
    sources: list[str] = Field(default_factory=list)
    parent_review_count: int = 0
    parent_review_avg: float | None = None
    hero_image_url: str | None = None
    gallery_image_urls: list[str] = Field(default_factory=list)
    faq: list[dict[str, Any]] | None = None
    is_active: bool = True
    season_year: int | None = Field(default=None, description="The summer these dates and prices are for.")
    last_season: bool = Field(default=False, description="True when season_year is before the summer parents are "
                              "planning now: the camp hasn't posted the new season yet.")
    season_note: str | None = Field(default=None, description="Say this to the parent whenever you give a date or price.")
    created_at: datetime | None = None
    updated_at: datetime | None = None
    sessions: list[SessionSummary] = Field(default_factory=list)
    trust_summary: TrustSummary | None = None
    detail_url: str | None = None
    map_point: MapPoint | None = None
    takes_questions: bool = Field(default=False, description="The camp has a confirmed contact, so a question sent "
                                  "through Bunkcheck reaches someone. When false, use the camp's own contact details.")


class CampAddress(BaseModel):
    """One camp page for the sitemap."""

    ref: str = Field(description="The camp's slug, or its id when it has none: /camps/{ref}.")
    updated: datetime | None = Field(default=None, description="When the listing last changed.")


class CampSearchResult(BaseModel):
    """Slimmer representation used in search results."""

    id: UUID
    slug: str | None = None
    name: str
    city: str
    state: str
    camp_type: str
    is_day_camp: bool = False
    is_sleepaway: bool = False
    is_specialty: bool = False
    primary_categories: list[str] = Field(default_factory=list)
    age_min: int | None = None
    age_max: int | None = None
    # Who the camp is for, in its own words: ages, or grades when that's all it gives.
    ages_label: str | None = None
    price_per_week: float | None = None
    price_min: float | None = None
    price_max: float | None = None
    weekly_price: float | None = Field(default=None, description="Lowest weekly price on file; None when the camp "
                                       "hasn't posted one per week. This is what a budget is checked against.")
    price_label: str = Field(default="Price not posted", description="The price as the card shows it, with its unit.")
    # None means the listing doesn't say, which is not a no.
    transportation: bool | None = None
    extended_care: bool | None = None
    meals_included: bool | None = None
    financial_aid: bool | None = None
    aca_accredited: bool | None = None
    verification_status: str
    last_updated_date: datetime | None = None
    season_year: int | None = None
    last_season: bool = Field(default=False, description="Price and dates are from last season; new ones not posted.")
    description_short: str | None = None
    hero_image_url: str | None = None
    distance_miles: float | None = None
    match_score: float | None = None
    match_reasons: list[str] = Field(default_factory=list)
    detail_url: str | None = None

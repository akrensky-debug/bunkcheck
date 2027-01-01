"""Camp detail and its trust summary: what a parent (or an assistant) sees for one camp."""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from campfinder.config import get_settings
from campfinder.database import get_supabase
from campfinder.models.camp import (
    CampDistance,
    MapPoint,
    AccreditationSummary,
    CampDetail,
    SessionSummary,
    TrustSummary,
)
from campfinder.seed.cities import resolve_location
from campfinder.services.ages import ages_label
from campfinder.services.errors import NotFound
from campfinder.services.geo import camp_point, miles_to_camp
from campfinder.services.price import day_prices, price_label
from campfinder.services.season import is_last_season, season_note

TRUST_IMPORTANT_FIELDS = [
    "price_min", "price_per_week", "sessions",
    "description_short", "transportation", "extended_care",
    "meals_included", "financial_aid", "refund_policy_summary",
    "special_needs_notes", "medical_support_notes",
]

# Yes/no facts a listing often leaves out, with the words a parent would use. The camps table
# holds NULL when the listing doesn't say; that stays None all the way out, because "not listed"
# is not "no".
LISTING_FACTS = {
    "extended_care": "extended care",
    "transportation": "transportation",
    "meals_included": "meals",
    "financial_aid": "financial aid",
}
NOT_LISTED_NOTE = ("The listing doesn't say whether this camp has {facts}. That is not a no: "
                   "say the listing doesn't say and suggest asking the camp.")


# For a list of camps: what an assistant must do with each camp's not_listed.
NOT_LISTED_LIST_NOTE = ("Facts named in a camp's not_listed aren't in its listing. That is not a no: never say the "
                        "camp doesn't offer them; say the listing doesn't say and suggest asking the camp.")


def current_license(camp: dict[str, Any], today: date | None = None) -> dict[str, Any] | None:
    """The camp's state license while it runs. Past its date we say nothing until the register is read again."""
    lic = camp.get("license")
    if not lic or date.fromisoformat(lic["expires"]) < (today or date.today()):
        return None
    return lic


def listing_fact(value: Any) -> bool | None:
    """A yes/no listing fact as stored: True, False, or None when the listing doesn't say."""
    return None if value is None else bool(value)


def not_listed(camp: dict[str, Any]) -> list[str]:
    """The listing facts this camp record carries as None, in a parent's words. A fact the record
    doesn't carry at all (a compare row has no financial_aid) is left out, not called unlisted."""
    return [label for field, label in LISTING_FACTS.items() if field in camp and camp[field] is None]


def not_listed_note(camp: dict[str, Any]) -> str | None:
    """What an assistant must say about the facts this camp's listing leaves out, or None."""
    labels = not_listed(camp)
    if not labels:
        return None
    facts = labels[0] if len(labels) == 1 else ", ".join(labels[:-1]) + " or " + labels[-1]
    return NOT_LISTED_NOTE.format(facts=facts)


def camp_url(camp: dict[str, Any]) -> str:
    """The camp's page on the site: by slug when it has one, else by id."""
    return f"{get_settings().frontend_url.rstrip('/')}/camps/{camp.get('slug') or camp['id']}"


def session_spots(s: dict[str, Any]) -> dict[str, Any]:
    """The spots fields of a session row, ready for SessionSummary / SessionResponse."""
    return {k: s.get(k) for k in ("spots_total", "spots_available", "spots_updated_at", "spots_source")}


def find_camp_row(ref: UUID | str) -> dict[str, Any]:
    """A live camp by id or slug. NotFound if missing or taken down."""
    client = get_supabase()
    ref = str(ref).strip()
    try:
        rows = client.table("camps").select("*").eq("id", str(UUID(ref))).execute().data
    except ValueError:
        rows = client.table("camps").select("*").eq("slug", ref.lower()).execute().data
    if not rows or rows[0].get("is_active") is False:  # taken down by its owner or the team
        raise NotFound("Camp not found")
    return rows[0]


def map_point(camp: dict[str, Any]) -> MapPoint | None:
    point = camp_point(camp)
    return MapPoint(lat=point[0], lng=point[1], exact=point[2]) if point else None


def distance_to_camp(ref: UUID | str, town: str) -> CampDistance:
    """How far a camp is from a town, for the top of its page. NotFound if we don't know either."""
    place = resolve_location(town)
    if not place:
        raise NotFound(f"We don't know {town!r} yet")
    camp = find_camp_row(ref)
    miles, point = miles_to_camp(*place[1], camp), camp_point(camp)
    if miles is None or point is None:
        raise NotFound("We can't place this camp on the map yet")
    return CampDistance(from_town=place[0], miles=round(miles, 2), exact=point[2])


def get_camp_detail(ref: UUID | str) -> CampDetail:
    """The full camp record with sessions and trust summary, by id or slug.
    NotFound if missing or taken down."""
    client = get_supabase()
    camp = find_camp_row(ref)
    cid = str(camp["id"])

    sessions = client.table("sessions").select("*").eq("camp_id", cid).order("start_date").execute().data or []
    field_sources = client.table("field_sources").select("*").eq("camp_id", cid).execute().data or []

    trust = build_trust_summary(camp, field_sources, bool(sessions))

    session_summaries = [
        SessionSummary(
            id=s["id"],
            name=s.get("name"),
            start_date=str(s["start_date"]),
            end_date=str(s["end_date"]),
            length_days=s.get("length_days"),
            length_weeks=float(s["length_weeks"]) if s.get("length_weeks") else None,
            price=float(s["price"]) if s.get("price") else None,
            full_season=s.get("full_season") or False,
            availability=s.get("availability", "unknown"),
            **session_spots(s),
        )
        for s in sessions
    ]

    by_day = day_prices(camp, sessions)
    contacts = client.table("camp_contacts").select("verified_at").eq("camp_id", cid).execute().data or []

    return CampDetail(
        takes_questions=any(c.get("verified_at") for c in contacts),
        id=camp["id"],
        slug=camp.get("slug"),
        name=camp["name"],
        operator_name=camp.get("operator_name"),
        website_url=camp.get("website_url"),
        registration_url=camp.get("registration_url"),
        email=camp.get("email"),
        phone=camp.get("phone"),
        street_address=camp.get("street_address"),
        city=camp["city"],
        state=camp["state"],
        zip=camp["zip"],
        region=camp.get("region"),
        camp_type=camp["camp_type"],
        is_day_camp=camp.get("is_day_camp") or False,
        is_sleepaway=camp.get("is_sleepaway") or False,
        is_specialty=camp.get("is_specialty") or False,
        primary_categories=list(camp.get("primary_categories") or []),
        secondary_categories=list(camp.get("secondary_categories") or []),
        gender_policy=camp.get("gender_policy"),
        age_min=camp.get("age_min"),
        age_max=camp.get("age_max"),
        grade_min=camp.get("grade_min"),
        grade_max=camp.get("grade_max"),
        ages_label=ages_label(camp),
        description_short=camp.get("description_short"),
        description_full=camp.get("description_full"),
        activities=list(camp.get("activities") or []),
        indoor_outdoor=camp.get("indoor_outdoor"),
        sports_focus=camp.get("sports_focus") or False,
        arts_focus=camp.get("arts_focus") or False,
        stem_focus=camp.get("stem_focus") or False,
        nature_focus=camp.get("nature_focus") or False,
        travel_field_trips=camp.get("travel_field_trips") or False,
        religious_affiliation=camp.get("religious_affiliation"),
        price_min=float(camp["price_min"]) if camp.get("price_min") else None,
        price_max=float(camp["price_max"]) if camp.get("price_max") else None,
        price_per_week=float(camp["price_per_week"]) if camp.get("price_per_week") else None,
        price_per=camp.get("price_per"),
        day_price_label=price_label({**camp, **by_day}) if by_day else None,
        fees=camp.get("fees") or [],
        price_on_request=camp.get("price_on_request") is True,
        license=current_license(camp),
        deposit_required=camp.get("deposit_required"),
        financial_aid=listing_fact(camp.get("financial_aid")),
        extended_care=listing_fact(camp.get("extended_care")),
        transportation=listing_fact(camp.get("transportation")),
        meals_included=listing_fact(camp.get("meals_included")),
        refund_policy_summary=camp.get("refund_policy_summary"),
        special_needs_notes=camp.get("special_needs_notes"),
        medical_support_notes=camp.get("medical_support_notes"),
        swim_waterfront_notes=camp.get("swim_waterfront_notes"),
        aca_accredited=camp.get("aca_accredited"),
        aca_source_url=camp.get("aca_source_url"),
        verification_status=camp.get("verification_status", "unverified"),
        last_reviewed_date=camp.get("last_reviewed_date"),
        last_updated_date=camp.get("last_updated_date"),
        sources=list(camp.get("sources") or []),
        parent_review_count=camp.get("parent_review_count") or 0,
        parent_review_avg=float(camp["parent_review_avg"]) if camp.get("parent_review_avg") else None,
        hero_image_url=camp.get("hero_image_url"),
        gallery_image_urls=list(camp.get("gallery_image_urls") or []),
        faq=camp.get("faq"),
        is_active=camp.get("is_active") if camp.get("is_active") is not None else True,
        season_year=camp.get("season_year"),
        last_season=is_last_season(camp.get("season_year")),
        season_note=season_note(camp.get("season_year")),
        created_at=camp.get("created_at"),
        updated_at=camp.get("updated_at"),
        sessions=session_summaries,
        trust_summary=trust,
        detail_url=camp_url(camp),
        map_point=map_point(camp),
    )


def build_trust_summary(
    camp: dict[str, Any],
    field_sources: list[dict[str, Any]],
    has_sessions: bool,
) -> TrustSummary:
    verified_fields = [
        fs["field_name"] for fs in field_sources
        if fs.get("source_type") in ("camp_verified", "team_verified", "camp_submitted")
    ]
    unverified_fields = [
        fs["field_name"] for fs in field_sources
        if fs.get("source_type") in ("public_web", "parent_reported")
    ]
    missing_fields: list[str] = []
    for field in TRUST_IMPORTANT_FIELDS:
        if field in ("price_min", "price_per_week") and camp.get("price_on_request") is True:
            continue  # the camp's stated policy is rates on request, so the price isn't a gap in the listing
        if field == "sessions":
            if not has_sessions:
                missing_fields.append("sessions")
        else:
            val = camp.get(field)
            if val is None or val == "" or val == []:
                missing_fields.append(field)

    return TrustSummary(
        verification_status=camp.get("verification_status", "unverified"),
        last_updated=camp.get("last_updated_date") or camp.get("updated_at"),
        fields_verified=verified_fields,
        fields_unverified=unverified_fields,
        fields_missing=missing_fields,
        accreditation=AccreditationSummary(
            status="confirmed" if camp.get("aca_accredited") else "not_confirmed",
            source=camp.get("aca_source_url"),
        ),
        confirmed_by_camp_at=max(
            (str(fs["last_verified"]) for fs in field_sources
             if fs.get("source_type") == "camp_verified" and fs.get("last_verified")),
            default=None,
        ),
    )

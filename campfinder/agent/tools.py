"""
Tools the Bunkcheck agent can call.

Camp tools (search, details, compare, plan) are public and are shared by the
in-app agent and the MCP server. Family tools read and write a single family's
profile and calendar, so they are only offered to the in-app agent, which
knows which family it is talking to.

Every tool returns a ToolOutput: `content` is what the model sees (compact
JSON), `ui` is an optional structured payload the frontend renders as cards.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Awaitable, Callable, Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError

from campfinder.activity.sources import find_sessions
from campfinder.database import get_supabase
from campfinder.models.brief import BriefField, BriefUpdate, Kid  # noqa: F401  (Kid: tool schemas)
from campfinder.models.compare import CompareRequest
from campfinder.models.coverage import AwayRange, WorkBlock
from campfinder.models.plan import PlanRequest, PlanSessionInput
from campfinder.models.search import SearchRequest
from campfinder.services.camp_types import day_or_overnight
from campfinder.services.camps import NOT_LISTED_LIST_NOTE, get_camp_detail, not_listed, not_listed_note
from campfinder.services.compare import compare_camps
from campfinder.services.coverage import check_coverage
from campfinder.services.errors import ServiceError
from campfinder.services.plan import build_summer_plan
from campfinder.services.price import NOT_POSTED, ON_REQUEST
from campfinder.services.search import run_search
from campfinder.services.season import is_last_season, planning_year
from campfinder.models.board import PickCreate
from campfinder.services import summer_board, summer_brief


class ToolError(Exception):
    """A tool failed in a way the model should hear about and can recover from."""


@dataclass
class ToolOutput:
    content: Any
    ui: dict[str, Any] | None = None

    def content_json(self) -> str:
        return json.dumps(self.content, default=str)


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------

LOCATION_HELP = (
    "Location as 'City, ST' (e.g. 'Providence, RI'). Coverage is the Northeast US "
    "(CT, MA, ME, NH, NJ, NY, PA, RI, VT) and the Chicago area (IL). Unknown cities return no results, so try "
    "the nearest larger city."
)

# The states we have camps in. Counted in data/camps on 31 December 2026: 1,013 camps, 107 of them
# in IL, all around Chicago. NY, NJ and PA are covered in part.
COVERED_STATES = {"CT", "IL", "MA", "ME", "NH", "NJ", "NY", "PA", "RI", "VT"}
OUTSIDE_COVERAGE = (
    "Bunkcheck covers the Northeast US (CT, MA, ME, NH, NJ, NY, PA, RI, VT) and the Chicago area "
    "(IL) today, so there is nothing for {location} yet."
)


def _empty_note(location: str, fallback: str) -> str:
    """Explain an empty result: outside our coverage, or just no match."""
    state = location.rsplit(",", 1)[-1].strip().upper() if "," in location else ""
    if len(state) == 2 and state.isalpha() and state not in COVERED_STATES:
        return OUTSIDE_COVERAGE.format(location=location)
    return fallback


class SearchCampsInput(BaseModel):
    location: str = Field(description=LOCATION_HELP)
    radius_miles: float = Field(default=30.0, ge=1, le=150)
    age: int | None = Field(default=None, ge=2, le=19, description="Child's age in years.")
    camp_type: Literal["day", "sleepaway", "specialty"] | None = Field(
        default=None,
        description="'day' is home every night; 'sleepaway' is overnight camp, nights away for a week or more; "
        "'specialty' is a focused program, usually by day. Leave unset for all. For a family that said day "
        "camp only, overnight camps are left out unless you ask for 'sleepaway'. A camp with day and overnight "
        "places comes up under either.",
    )
    categories: list[str] | None = Field(
        default=None,
        description="Interest categories to match, e.g. sports, arts, STEM, nature, outdoor.",
    )
    weeks: list[date] | None = Field(
        default=None, description="Monday dates of the weeks the family needs covered."
    )
    max_price_per_week: float | None = Field(default=None, ge=0)
    requires_transport: bool = False
    requires_extended_care: bool = False
    requires_meals: bool = False
    requires_financial_aid: bool = False
    requires_accreditation: bool = False
    sort: Literal["best_match", "distance", "price"] = "best_match"
    limit: int = Field(default=8, ge=1, le=20)


class FindSessionsInput(BaseModel):
    location: str = Field(description=LOCATION_HELP)
    radius_miles: float = Field(default=25.0, ge=1, le=150)
    age: int | None = Field(default=None, ge=2, le=19)
    categories: list[str] | None = None
    max_price_per_week: float | None = Field(default=None, ge=0)
    starts_on_or_after: date | None = None
    ends_on_or_before: date | None = None
    limit: int = Field(default=15, ge=1, le=40)


class GetCampDetailsInput(BaseModel):
    camp_id: UUID


class CompareCampsInput(BaseModel):
    camp_ids: list[UUID] = Field(min_length=2, max_length=5)
    reference_location: str | None = Field(
        default=None, description="Family's home, 'City, ST', to compute distances."
    )


class PlanSession(BaseModel):
    camp_id: UUID
    session_id: UUID


class BuildSummerPlanInput(BaseModel):
    sessions: list[PlanSession] = Field(min_length=1, max_length=20)
    summer_start: date
    summer_end: date


# Kid and the profile fields live with the summer brief (campfinder/models/brief.py).
UpdateFamilyProfileInput = BriefUpdate


class AddToBoardInput(BaseModel):
    child_name: str = Field(description="The kid's first name, as saved in the profile.")
    week_of: date = Field(description="Any day in the week the camp is for.")
    camp_id: UUID
    session_id: UUID | None = None
    chosen: bool = Field(default=False, description="True only when the parent picked this camp for the week; "
                         "otherwise it goes on the week's shortlist (up to 3).")


class NotSureInput(BaseModel):
    field: BriefField = Field(description="The question the parent can't answer yet.")
    skip: bool = Field(default=False, description="True for 'skip for now'; false for 'not sure yet', which asks again when it matters.")


class CalendarEventInput(BaseModel):
    title: str = Field(description="Short title, e.g. 'Maya: Riverside Soccer Camp'.")
    start_date: date
    end_date: date = Field(description="Inclusive last day.")
    child_name: str | None = None
    camp_id: UUID | None = None
    session_id: UUID | None = None
    notes: str | None = Field(default=None, description="Drop-off time, what to pack, deadlines.")


class AddToCalendarInput(BaseModel):
    events: list[CalendarEventInput] = Field(min_length=1, max_length=20)


class ListCalendarInput(BaseModel):
    pass


class CheckCoverageInput(BaseModel):
    suggest_camps: bool = Field(default=True, description="Suggest nearby camps for weeks that aren't covered.")


class RemoveFromCalendarInput(BaseModel):
    event_id: UUID


# ---------------------------------------------------------------------------
# Camp tools
# ---------------------------------------------------------------------------

def _compact_camp(c: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "id", "name", "city", "state", "camp_type", "primary_categories", "age_min", "age_max", "ages_label",
        "price_per_week", "weekly_price", "price_label", "distance_miles", "transportation", "extended_care", "meals_included",
        "financial_aid", "aca_accredited", "verification_status", "match_reasons", "season_year",
    )
    out = {k: c.get(k) for k in keys if c.get(k) not in (None, [], "")}
    if unlisted := not_listed(c):
        out["not_listed"] = unlisted  # the listing doesn't say; never read as no
    if day_or_overnight(c):
        out["day_or_overnight"] = True  # takes both: say which sessions are which
    if c.get("last_season"):
        out["last_season"] = True  # price is last season's: say so
    return out


def _day_camp_only(family_id: str | None) -> bool:
    """The family said overnight camp isn't an option."""
    if not family_id:
        return False
    try:
        return load_family_profile(family_id).get("sleepaway") is False
    except Exception:
        return False  # a missing profile never blocks a search


async def search_camps_tool(inp: SearchCampsInput, family_id: str | None = None) -> ToolOutput:
    day_only = inp.camp_type is None and _day_camp_only(family_id)
    req = SearchRequest(
        **inp.model_dump(exclude={"weeks"}),
        weeks=[w.isoformat() for w in inp.weeks] if inp.weeks else None,
        day_only=day_only,
    )
    res = await run_search(req)
    camps = [r.model_dump(mode="json") for r in res.results]
    if not camps:
        _record_unmet_demand(inp)
    return ToolOutput(
        content={
            "total": res.total,
            "camps": [_compact_camp(c) for c in camps],
            "note": _empty_note(inp.location, "No camps matched. Widen the radius, drop a filter, or try a nearby city.")
            if not camps else search_note(camps, inp.max_price_per_week),
            **({"day_camp_only": "Overnight camps were left out: this family said day camp only."} if day_only else {}),
        },
        ui={"type": "camps", "camps": camps, "query": inp.model_dump(mode="json", exclude_none=True)},
    )


def search_note(camps: list[dict[str, Any]], budget: float | None) -> str | None:
    """What the assistant must say about prices and unlisted facts, counted from the cards it is given. A caller that
    shows fewer cards (the MCP widget shows MAX_CARDS) calls this again with the cards it shows."""
    notes = []
    if budget is not None:
        unpriced = sum(1 for c in camps if c.get("weekly_price") is None)
        if unpriced:
            notes.append(
                f"{unpriced} of these have no weekly price posted (price_label), so they are listed after the "
                f"camps at or under ${budget:,.0f}/week. Don't call them within budget: say the price isn't "
                "posted, or give the price they do list with its unit.")
    old = sum(1 for c in camps if c.get("last_season") and c.get("price_label") not in (NOT_POSTED, ON_REQUEST))
    if old:
        notes.append(f"{old} of these show last season's prices (last_season); {planning_year()} prices "
                     "aren't posted yet. Say so when you mention a price: last season's is a reference only and "
                     "likely to change.")
    if any(not_listed(c) for c in camps):
        notes.append(NOT_LISTED_LIST_NOTE)
    return " ".join(notes) or None


def _record_unmet_demand(inp: SearchCampsInput) -> None:
    """Log a search that found nothing, anonymously, to the shared demand dataset."""
    try:
        get_supabase().table("activity_demand").insert({
            "location": inp.location,
            "ages": [inp.age] if inp.age is not None else [],
            "kinds": ["camp"],
            "categories": inp.categories or [],
            "weeks": [w.isoformat() for w in inp.weeks or []],
            "max_price_per_week": inp.max_price_per_week,
            "needs": [n for n, on in (("extended care", inp.requires_extended_care),
                                      ("transportation", inp.requires_transport),
                                      ("meals", inp.requires_meals)) if on],
            "results_shown": 0,
            "satisfied": False,
        }).execute()
    except Exception:
        pass  # demand logging never blocks the family


LAST_YEAR = timedelta(weeks=52)  # same weekday, a year back


async def find_sessions_tool(inp: FindSessionsInput) -> ToolOutput:
    args = dict(near=inp.location, api_base="", radius_miles=inp.radius_miles, age=inp.age,
                categories=inp.categories, max_price_per_week=inp.max_price_per_week, open_only=True, limit=inp.limit)
    matches = await find_sessions(starts_on_or_after=inp.starts_on_or_after,
                                  ends_on_or_before=inp.ends_on_or_before, **args)
    # Most camps post next summer's dates in winter. For a window in the summer being planned,
    # also show camps that ran the same week last season, marked, rather than an empty answer.
    window = [d for d in (inp.starts_on_or_after, inp.ends_on_or_before) if d]
    if window and all(d.year == planning_year() for d in window) and len(matches) < inp.limit:
        seen = {p.id for _, p in matches}
        older = await find_sessions(
            starts_on_or_after=inp.starts_on_or_after - LAST_YEAR if inp.starts_on_or_after else None,
            ends_on_or_before=inp.ends_on_or_before - LAST_YEAR if inp.ends_on_or_before else None, **args)
        matches += [(s, p) for s, p in older if p.id not in seen][: inp.limit - len(matches)]
    rows = [
        {"camp_id": str(p.id), "camp": p.name, "session_id": str(s.id), "session": s.name,
         "start_date": s.start_date.isoformat(), "end_date": s.end_date.isoformat(),
         "price": s.price, "availability": s.availability, "distance_miles": p.distance_miles,
         **({"last_season": True} if is_last_season(s.start_date.year) else {})}
        for s, p in matches
    ]
    old = sum(1 for r in rows if r.get("last_season"))
    note = (_empty_note(inp.location, "Nothing open in that window.") if not rows else
            f"{old} of these are last season's dates and prices for the same week (last_season); "
            f"{planning_year()} dates aren't posted yet. Say so, and that these are a reference only and likely to "
            "change; the camp's page can alert them when they're out."
            if old else None)
    ui_sessions = [
        {
            "session_id": str(s.id), "name": s.name, "start_date": s.start_date.isoformat(),
            "end_date": s.end_date.isoformat(), "price": s.price, "availability": s.availability,
            "last_season": is_last_season(s.start_date.year),
            "camp": {
                "id": str(p.id), "name": p.name, "city": p.location.city, "state": p.location.state,
                "distance_miles": p.distance_miles, "price_per_week": p.price.per_week,
                "age_min": p.ages.min, "age_max": p.ages.max,
                "verification_status": p.verification.status,
                "extended_care": p.logistics.extended_care, "transportation": p.logistics.transportation,
                "financial_aid": p.price.financial_aid, "match_reasons": p.match_reasons,
            },
        }
        for s, p in matches
    ]
    return ToolOutput(
        content={"sessions": rows, "note": note},
        ui={"type": "sessions", "sessions": ui_sessions},
    )


async def get_camp_details_tool(inp: GetCampDetailsInput) -> ToolOutput:
    camp = get_camp_detail(inp.camp_id)
    detail = camp.model_dump(mode="json", exclude_none=True)
    full = camp.model_dump(mode="json")
    if unlisted := not_listed(full):
        detail["not_listed"] = unlisted
        detail["not_listed_note"] = not_listed_note(full)
    for noisy in ("gallery_image_urls", "hero_image_url", "created_at", "updated_at"):
        detail.pop(noisy, None)
    return ToolOutput(content=detail, ui={"type": "camp_detail", "camp": detail})


async def compare_camps_tool(inp: CompareCampsInput) -> ToolOutput:
    res = compare_camps(CompareRequest(**inp.model_dump()))
    data = res.model_dump(mode="json")
    content = dict(data)
    if any(not_listed(c) for c in data["camps"]):
        content["camps"] = [{**c, "not_listed": not_listed(c)} if not_listed(c) else c for c in data["camps"]]
        content["note"] = NOT_LISTED_LIST_NOTE
    return ToolOutput(content=content, ui={"type": "comparison", **data})


async def build_summer_plan_tool(inp: BuildSummerPlanInput) -> ToolOutput:
    if inp.summer_end <= inp.summer_start:
        raise ToolError("summer_end must be after summer_start")
    res = build_summer_plan(PlanRequest(
        camp_sessions=[PlanSessionInput(**s.model_dump()) for s in inp.sessions],
        summer_start=inp.summer_start,
        summer_end=inp.summer_end,
    ))
    data = res.model_dump(mode="json")
    return ToolOutput(content=data, ui={"type": "plan", **data})


# ---------------------------------------------------------------------------
# Family tools
# ---------------------------------------------------------------------------

def load_family_profile(family_id: str) -> dict[str, Any]:
    rows = get_supabase().table("families").select("profile").eq("id", family_id).execute().data
    if not rows:
        raise ToolError("Family not found")
    return rows[0]["profile"] or {}


def list_family_events(family_id: str) -> list[dict[str, Any]]:
    return (
        get_supabase().table("family_events").select("*")
        .eq("family_id", family_id).order("start_date").execute().data or []
    )


def _profile_output(profile: dict[str, Any]) -> ToolOutput:
    q = summer_brief.next_question(profile, date.today())
    content: dict[str, Any] = {"saved": True, "profile": profile}
    if q:
        content["next_question"] = q.model_dump(exclude_none=True)
    return ToolOutput(content=content, ui={"type": "profile", "profile": profile})


async def update_family_profile_tool(inp: UpdateFamilyProfileInput, family_id: str) -> ToolOutput:
    load_family_profile(family_id)  # a missing family is a ToolError
    return _profile_output(summer_brief.update_brief(family_id, inp, "said"))


async def add_to_board_tool(inp: AddToBoardInput, family_id: str) -> ToolOutput:
    try:
        summer_board.add_pick(family_id, PickCreate(
            child_name=inp.child_name, week_of=inp.week_of, camp_id=inp.camp_id, session_id=inp.session_id,
            state="chosen" if inp.chosen else "idea",
        ))
    except ServiceError as e:
        raise ToolError(e.detail) from e
    board = await summer_board.build_board(family_id)
    content = {
        "planned": f"{board.planned} of {board.weeks_needed} weeks planned",
        "start_with": board.start_with.isoformat() if board.start_with else None,
        "cost": board.cost,
    }
    return ToolOutput(content=content, ui={"type": "board", "planned": board.planned, "weeks_needed": board.weeks_needed})


async def not_sure_tool(inp: NotSureInput, family_id: str) -> ToolOutput:
    load_family_profile(family_id)
    return _profile_output(summer_brief.skip(family_id, inp.field, not_sure=not inp.skip))


async def check_coverage_tool(inp: CheckCoverageInput, family_id: str) -> ToolOutput:
    try:
        result = await check_coverage(family_id, with_options=inp.suggest_camps)
    except ValueError as e:
        raise ToolError(str(e)) from e
    data = result.model_dump(mode="json")
    content = {
        "care_hours": data["care_hours"],
        "notes": data["notes"],
        "kids": [
            {
                "name": k["name"],
                "weeks": [
                    {key: w[key] for key in ("week_of", "status", "covered_by", "away", "gaps", "check_hours")
                     if w[key] not in ([], None)}
                    | ({"options": [
                        {o_key: o[o_key] for o_key in ("name", "city", "distance_miles", "extended_care",
                                                       "start_date", "end_date", "last_season", "camp_id",
                                                       "session_id")}
                        for o in w["options"]
                    ]} if w["options"] else {})
                    for w in k["weeks"] if w["status"] != "not_needed"
                ],
            }
            for k in data["kids"]
        ],
    }
    return ToolOutput(content=content, ui={"type": "coverage", **data})


async def add_to_calendar_tool(inp: AddToCalendarInput, family_id: str) -> ToolOutput:
    rows = []
    for e in inp.events:
        if e.end_date < e.start_date:
            raise ToolError(f"'{e.title}' ends before it starts")
        rows.append({"family_id": family_id, **e.model_dump(mode="json", exclude_none=True)})
    get_supabase().table("family_events").insert(rows).execute()
    events = list_family_events(family_id)
    return ToolOutput(
        content={"added": len(rows), "calendar": [_compact_event(e) for e in events]},
        ui={"type": "calendar", "events": events},
    )


async def list_calendar_tool(inp: ListCalendarInput, family_id: str) -> ToolOutput:
    events = list_family_events(family_id)
    return ToolOutput(content={"calendar": [_compact_event(e) for e in events]}, ui={"type": "calendar", "events": events})


async def remove_from_calendar_tool(inp: RemoveFromCalendarInput, family_id: str) -> ToolOutput:
    res = (
        get_supabase().table("family_events").delete()
        .eq("id", str(inp.event_id)).eq("family_id", family_id).execute()
    )
    if not res.data:
        raise ToolError("No such event on this family's calendar")
    events = list_family_events(family_id)
    return ToolOutput(content={"removed": True, "calendar": [_compact_event(e) for e in events]}, ui={"type": "calendar", "events": events})


def _compact_event(e: dict[str, Any]) -> dict[str, Any]:
    keys = ("id", "title", "start_date", "end_date", "child_name", "camp_id", "session_id", "notes")
    return {k: e[k] for k in keys if e.get(k) is not None}


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

@dataclass
class ToolSpec:
    name: str
    description: str
    input_model: type[BaseModel]
    fn: Callable[..., Awaitable[ToolOutput]]
    family: bool = False  # needs a family_id
    status: str = ""  # shown in the UI while the tool runs
    family_optional: bool = False  # public, but also gets the family_id when there is one
    needs_channel: bool = False  # also gets who is calling: site, chatgpt, claude, assistant
    writes: bool = False  # changes something outside the conversation (MCP annotations say so)


CAMP_TOOLS: list[ToolSpec] = [
    ToolSpec(
        "search_camps",
        "Search verified summer camps near a location, filtered by the child's age, camp type, "
        "interests, budget, weeks and logistics. Returns ranked camps with match reasons. "
        "Results are also shown to the parent as cards, so do not repeat every field back.",
        SearchCampsInput, search_camps_tool, family_optional=True, status="Searching camps",
    ),
    ToolSpec(
        "find_sessions",
        "Open camp sessions that fit a child and a date window, soonest first, e.g. everything "
        "for an 8-year-old the week of July 6. Use this to fill specific weeks or check gaps.",
        FindSessionsInput, find_sessions_tool, status="Checking open weeks",
    ),
    ToolSpec(
        "get_camp_details",
        "Full record for one camp: sessions with dates and prices, policies, contact and "
        "registration links, and a trust summary of which fields are verified or missing.",
        GetCampDetailsInput, get_camp_details_tool, status="Reading camp details",
    ),
    ToolSpec(
        "compare_camps",
        "Side-by-side comparison of 2-5 camps with plain-language differences.",
        CompareCampsInput, compare_camps_tool, status="Comparing camps",
    ),
    ToolSpec(
        "build_summer_plan",
        "Lay chosen camp sessions onto the summer week by week. Returns covered weeks, gaps, "
        "overlaps and total cost. Session ids come from get_camp_details.",
        BuildSummerPlanInput, build_summer_plan_tool, status="Building the summer plan",
    ),
]

FAMILY_TOOLS: list[ToolSpec] = [
    ToolSpec(
        "update_family_profile",
        "Save durable facts about this family so they carry over to future conversations: home "
        "location, kids (first name, age, interests, needs), summer dates, the weeks they want camp "
        "(camp_weeks), whether overnight camp is an option (sleepaway), budget, logistics. "
        "Save as soon as the parent shares something durable. Only fields you pass are changed.",
        UpdateFamilyProfileInput, update_family_profile_tool, family=True, status="Saving to your family profile",
    ),
    ToolSpec(
        "add_to_summer_board",
        "Put a camp on the family's Summer Board for one kid and one week: on the week's shortlist, or as "
        "the week's pick when the parent chose it. The parent sees the board on the Summer page. Use camp "
        "and session ids from search or coverage results only. Choosing is not registering.",
        AddToBoardInput, add_to_board_tool, family=True, status="Adding to your Summer Board",
    ),
    ToolSpec(
        "not_sure_yet",
        "The parent doesn't know an answer yet, or wants to skip a question (kids, home, school, camp_weeks, "
        "sleepaway, care_hours, interests, weekly_budget, max_drive_minutes, booked_elsewhere). Saves a "
        "default marked as a guess where one helps, and moves on. 'Not sure' comes back when it matters; "
        "'skip' waits in the Finish later list.",
        NotSureInput, not_sure_tool, family=True, status="Noting that for later",
    ),
    ToolSpec(
        "add_to_family_calendar",
        "Put camp sessions or other commitments on the family's shared calendar, which the "
        "parent can subscribe to from Google, Apple or Outlook Calendar. Only add what the "
        "parent has chosen.",
        AddToCalendarInput, add_to_calendar_tool, family=True, status="Updating your calendar",
    ),
    ToolSpec(
        "check_summer_coverage",
        "Check, week by week and for each kid, whether the summer is covered: the hours when every "
        "parent is at work (from the saved work schedule), only in the weeks the family wants camp "
        "(camp_weeks; other weeks come back not_needed), minus vacations and travel, against the "
        "camps and commitments on the family calendar. Reports covered, open and partly covered "
        "weeks, camps whose hours need confirming, and nearby camps for the open weeks. Save work "
        "hours and trips with update_family_profile first.",
        CheckCoverageInput, check_coverage_tool, family=True, status="Checking your summer coverage",
    ),
    ToolSpec(
        "list_family_calendar",
        "Everything currently on the family's calendar.",
        ListCalendarInput, list_calendar_tool, family=True, status="Checking your calendar",
    ),
    ToolSpec(
        "remove_from_family_calendar",
        "Remove one event from the family's calendar by its id.",
        RemoveFromCalendarInput, remove_from_calendar_tool, family=True, status="Updating your calendar",
    ),
]

ALL_TOOLS = {t.name: t for t in CAMP_TOOLS + FAMILY_TOOLS}

# Registration day (watch, record, checklist, propose a package) adds its tools to the lists above.
import campfinder.agent.booking_tools  # noqa: E402,F401


# Year-round activities (classes, lessons, leagues) add their tools to the lists above.
import campfinder.agent.activity_tools  # noqa: E402,F401


# Inquiries (a parent's question to a camp, sent after the parent says yes) add theirs.
import campfinder.agent.inquiry_tools  # noqa: E402,F401


def _inline_refs(schema: dict[str, Any]) -> dict[str, Any]:
    """Inline $defs so each tool's input_schema is a single self-contained object."""
    defs = schema.pop("$defs", {})

    def walk(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                return walk(dict(defs[node["$ref"].split("/")[-1]]))
            return {k: walk(v) for k, v in node.items() if k != "title"}
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    return walk(schema)


def input_schema(spec: ToolSpec) -> dict[str, Any]:
    return _inline_refs(spec.input_model.model_json_schema())


def anthropic_tools(include_family: bool) -> list[dict[str, Any]]:
    specs = CAMP_TOOLS + (FAMILY_TOOLS if include_family else [])
    return [
        {
            "name": s.name,
            "description": s.description,
            "input_schema": input_schema(s),
            "eager_input_streaming": True,
        }
        for s in specs
    ]


async def run_tool(name: str, raw_input: Any, family_id: str | None = None, channel: str = "site") -> ToolOutput:
    """Validate the model's input and run the tool. Raises ToolError on any failure.

    channel is who is calling, set by the server (the MCP host, or "site" for our own agent),
    never by the model."""
    spec = ALL_TOOLS.get(name)
    if spec is None or (spec.family and not family_id):
        raise ToolError(f"Unknown tool: {name}")
    try:
        inp = spec.input_model.model_validate(raw_input if isinstance(raw_input, dict) else {})
    except ValidationError as e:
        raise ToolError(f"Invalid input: {e.errors(include_url=False)}") from e
    try:
        if spec.needs_channel:
            return await spec.fn(inp, family_id, channel)
        if spec.family or spec.family_optional:
            return await spec.fn(inp, family_id)
        return await spec.fn(inp)
    except ServiceError as e:
        raise ToolError(e.detail) from e
    except HTTPException as e:  # family and booking services still raise these
        raise ToolError(str(e.detail)) from e

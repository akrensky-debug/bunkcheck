"""Read one camp page for the day registration opens for the summer parents are planning.

Only the paragraphs that talk about registration go to Claude, so a page costs a few thousand
tokens. The answer must quote the page: a date whose quote isn't on the page is dropped.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, time
from typing import Any

import anthropic
from pydantic import BaseModel, Field, ValidationError

from campfinder.config import get_settings

MONTHS = r"jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
WORDS = re.compile(r"regist|enrol|sign[\s-]?ups?\b|application|lottery|on sale|tuition", re.I)
DATEISH = re.compile(rf"\b(?:{MONTHS})[a-z]*\.?\s+\d{{1,2}}|\b\d{{1,2}}/\d{{1,2}}\b", re.I)
SPAN, MAX_CHARS = 350, 6000


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace(" ", " ").replace("’", "'")).strip().lower()


def snippets(text: str) -> str:
    """The parts of the page near a registration word that also carry a date, merged and capped."""
    spans: list[list[int]] = []
    for m in WORDS.finditer(text):
        a, b = max(0, m.start() - SPAN), min(len(text), m.end() + SPAN)
        if not DATEISH.search(text, a, b):
            continue
        if spans and a <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], b)
        else:
            spans.append([a, b])
    out = "\n...\n".join(text[a:b].strip() for a, b in spans)
    return out[:MAX_CHARS]


class Opening(BaseModel):
    found: bool = Field(description="True only if the page states when registration opens for the season")
    season_year: int | None = Field(None, description="The summer the registration is for, e.g. 2027")
    opens_on: date | None = Field(None, description="The day registration opens, YYYY-MM-DD")
    opens_time: str | None = Field(None, description="Local time it opens, 24h HH:MM, if the page gives one")
    opens_for: str | None = Field(None, description="Who this date is for if not everyone: 'new families', 'lottery entries'")
    quote: str | None = Field(None, description="The page's exact words that give the date, copied verbatim")
    note: str | None = Field(None, description="Anything a person checking this should know: an earlier window, a year inferred")


SYSTEM = """You read a summer camp's own web page and record the day registration opens.

Rules:
- Only what the page states. If it doesn't say when registration opens for the season asked about, set found to false.
- If there are several dates (returning families first, then new families), record the date a new family can register, and put the earlier one in note.
- A date with no year: use the year that makes sense for the season asked about, and say so in note.
- quote must be copied exactly from the page text, short (one sentence or line), and must contain the date.
- Never record a date from last season, a deadline, a camp session date or a price change as the opening date.
Record your answer by calling record_opening once."""

TOOL = {
    "name": "record_opening",
    "description": "Record when registration opens, or found=false. Call it exactly once.",
    "input_schema": Opening.model_json_schema(),
}


@dataclass
class Found:
    season_year: int
    opens_on: date
    opens_time: str | None
    opens_for: str | None
    quote: str
    note: str | None


_MONTH_NAMES = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
_WRITTEN = re.compile(rf"\b({MONTHS})[a-z]*\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(20\d\d)\b", re.I)
_NUMERIC = re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b")


def year_disagrees(quote: str, day: date) -> bool:
    """True when the quote writes this very day with a different year ("January 14, 2026" for a
    2027 date). A year elsewhere in the sentence ("Summer 2027 opens December 7") doesn't count."""
    written = [(_MONTH_NAMES.index(m.group(1)[:3].lower()) + 1, int(m.group(2)), int(m.group(3)))
               for m in _WRITTEN.finditer(quote)]
    written += [(int(m.group(1)), int(m.group(2)), int(m.group(3))) for m in _NUMERIC.finditer(quote)]
    same_day = [y for mo, d, y in written if (mo, d) == (day.month, day.day)]
    return bool(same_day) and day.year not in same_day


def check(answer: Opening, page_text: str, season: int) -> Found | None:
    """Keep the answer only if it is for this season, in a sensible window, and quoted from the page."""
    if not (answer.found and answer.opens_on and answer.quote and answer.season_year == season):
        return None
    if not date(season - 1, 7, 1) <= answer.opens_on <= date(season, 8, 31):
        return None
    if norm(answer.quote) not in norm(page_text):
        return None
    if year_disagrees(answer.quote, answer.opens_on):
        return None   # the page prints this day with another year: last year's page, or a typo
    t = answer.opens_time
    if t:
        try:
            t = time.fromisoformat(t).strftime("%H:%M")
        except ValueError:
            t = None
    who = (answer.opens_for or "").strip()
    return Found(season, answer.opens_on, t, None if not who or who.lower() == "everyone" else who,
                 answer.quote.strip(), answer.note)


async def read_page(camp_name: str, url: str, page_text: str, season: int, today: date, *,
                    client: anthropic.AsyncAnthropic | None = None) -> Found | None:
    part = snippets(page_text)
    if not part:
        return None
    client = client or anthropic.AsyncAnthropic(api_key=get_settings().anthropic_api_key or None)
    response = await client.beta.messages.create(
        model=get_settings().ingest_model, max_tokens=4000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        output_config={"effort": "low"},
        system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
        tools=[TOOL], tool_choice={"type": "auto"},
        messages=[{"role": "user", "content": (
            f"Today is {today.isoformat()}. Season asked about: summer {season}.\n"
            f"Camp: {camp_name}\nPage: {url}\n\nThe page's registration paragraphs:\n<<<\n{part}\n>>>")}],
    )
    if response.stop_reason == "refusal":
        return None
    call: Any = next((b for b in response.content if b.type == "tool_use" and b.name == TOOL["name"]), None)
    if call is None:
        return None
    try:
        return check(Opening.model_validate(call.input), page_text, season)
    except ValidationError:
        return None

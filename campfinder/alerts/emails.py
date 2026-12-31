"""
Registration alert emails to parents. Signed as Bunkcheck. Each one says why it came
("you asked us to tell you") and carries the link that stops it. Camp facts only.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

from campfinder.booking.service import _fmt_when, has_time, local_tz
from campfinder.config import get_settings
from campfinder.emails import layout
from campfinder.mailer import Email

if TYPE_CHECKING:
    from campfinder.alerts.service import Item


def _site() -> str:
    return get_settings().frontend_url.rstrip("/")


def _what(camp: dict[str, Any], session: dict[str, Any] | None) -> str:
    return f"{camp['name']} ({session['name']})" if session and session.get("name") else camp["name"]


def confirm(to: str, camp: dict[str, Any], session: dict[str, Any] | None, token: str) -> Email:
    link = f"{_site()}/alerts/{token}"
    what = _what(camp, session)
    text = (f"Hi,\n\nConfirm this address and we'll email you when registration opens for {what}.\n\n"
            f"Confirm: {link}\n\n"
            "If you didn't ask for this, ignore this email. We won't write again.\n\nBunkcheck")
    body = (f"<p style='margin:0'>We'll email you when <strong>{html.escape(what)}</strong> posts its date, the day "
            "before registration opens, and when it opens.</p>"
            + layout.button("Confirm my alerts", link)
            + layout.note("Didn't ask for this? Ignore this email and we won't write again."))
    html_ = layout.wrap(body, heading="Confirm your alerts",
                        preheader=f"One tap and we'll email you when registration opens for {what}.",
                        why="Someone asked for registration alerts on Bunkcheck with this address.")
    return Email(to=to, subject=f"Confirm your registration alerts for {camp['name']}", html=html_, text=text,
                 from_name=layout.BUNKCHECK)


def _day(opens_at: datetime, now_day: Any) -> str:
    days = (opens_at.astimezone(local_tz()).date() - now_day).days
    return "today" if days <= 0 else "tomorrow" if days == 1 else ""


def _time_unknown(item: "Item", today: Any) -> bool:
    """It opens today, but the camp gave no time, so it may not be open yet."""
    return (item.kind == "open_now" and not has_time(item.opens_at)
            and item.opens_at.astimezone(local_tz()).date() == today)


def line(item: "Item", today: Any) -> str:
    what = _what(item.camp, item.session)
    when = _fmt_when(item.opens_at)
    if item.kind == "open_now":
        closes = f" It closes {_fmt_when(item.closes_at)}." if item.closes_at else ""
        if _time_unknown(item, today):
            return f"{what}: registration opens today. The camp didn't give a time, so check its site.{closes}"
        return f"{what}: registration is open now.{closes}"
    if item.kind == "opens_soon":
        return f"{what}: registration opens {_day(item.opens_at, today)}, {when}."
    return f"{what}: registration opens {when}. We'll email you again the day before and when it opens."


def _soonest(items: list["Item"]) -> list["Item"]:
    """Open now first, then by opening time: the order the parent has to act in."""
    return sorted(items, key=lambda i: (i.kind != "open_now", i.opens_at))


def _short(i: "Item", today: Any) -> str:
    """'Lakeside Arts opens tomorrow', for a subject line: the camp and when, nothing else."""
    if _time_unknown(i, today):
        return f"{i.camp['name']} opens today"
    if i.kind == "open_now":
        return f"{i.camp['name']} is open now"
    if i.kind == "opens_soon":
        return f"{i.camp['name']} opens {_day(i.opens_at, today)}"
    return f"{i.camp['name']} opens {_fmt_when(i.opens_at).split(' at ')[0].split(' ', 1)[1]}"


def subject(items: list["Item"], today: Any) -> str:
    """The news goes in the subject: which camp opens first, and when."""
    if len(items) > 1:
        soonest = _soonest(items)
        if len(items) == 2:
            return f"{_short(soonest[0], today)}. {_short(soonest[1], today)}."
        return f"{_short(soonest[0], today)}, plus {len(items) - 1} more"
    i = items[0]
    if _time_unknown(i, today):
        return f"Registration opens today: {i.camp['name']}"
    if i.kind == "open_now":
        return f"Registration is open: {i.camp['name']}"
    if i.kind == "opens_soon":
        return f"Registration opens {_day(i.opens_at, today)}: {i.camp['name']}"
    return f"Registration opens {_fmt_when(i.opens_at).split(' at ')[0]}: {i.camp['name']}"


def _heading(i: "Item", today: Any) -> str:
    if _time_unknown(i, today):
        return "Registration opens today"
    if i.kind == "open_now":
        return "Registration is open"
    if i.kind == "opens_soon":
        return f"Registration opens {_day(i.opens_at, today)}"
    return f"Registration opens {i.opens_at.astimezone(local_tz()):%B %-d}"


def _clock(ts: datetime) -> str:
    return f"{ts.astimezone(local_tz()):%I:%M %p}".lstrip("0").lower()


def _detail(i: "Item", today: Any) -> str:
    """The line under the camp's name: the hour, or that we don't have it. The tile and the headline
    already give the day."""
    closes = f"It closes {_fmt_when(i.closes_at)}." if i.closes_at else ""
    if _time_unknown(i, today):
        return f"The camp didn't give a time, so check its site. {closes}".strip()
    if i.kind == "open_now":
        return closes
    when = f"It opens at {_clock(i.opens_at)}." if has_time(i.opens_at) else "The camp hasn't given a time yet."
    return f"{when} We'll email you again the day before and when it opens." if i.kind == "announced" else when


def _place(camp: dict[str, Any]) -> str:
    return ", ".join(x for x in (camp.get("city"), camp.get("state")) if x)


@dataclass
class _Links:
    label: str          # the main action
    url: str
    forms: str | None   # "Get your forms ready", when it isn't the main action
    source: str | None  # the camp's page the date came from
    register: str | None
    stop: str


def _links(i: "Item", today: Any) -> _Links:
    site = _site()
    register = i.camp.get("registration_url") or i.source_url
    ready = f"{site}/register/{i.camp['id']}"
    stop = f"{site}/alerts/{i.alert['token']}"
    # Register is the button only once registration is open; before that the camp's form is
    # closed, so the button is getting forms ready and the camp's page is a quiet link.
    if register and i.kind == "open_now":
        label = "Go to the camp's site" if _time_unknown(i, today) else "Register on the camp's site"
        return _Links(label, register, ready, i.source_url, register, stop)
    return _Links("Get your forms ready", ready, None, i.source_url, register, stop)


def _text(i: "Item", today: Any) -> str:
    x = _links(i, today)
    return "\n".join(filter(None, [
        f"- {line(i, today)}",
        f"  {x.label}: {x.url}",
        f"  Get your forms ready: {x.forms}" if x.forms else None,
        f"  The camp's registration page: {x.register}" if x.register and not x.forms else None,
        f"  Stop alerts for {i.camp['name']}: {x.stop}",
    ]))


def _tile(i: "Item", today: Any) -> str:
    return layout.date_tile(i.opens_at.astimezone(local_tz()).date(),
                            open_now=i.kind == "open_now" and not _time_unknown(i, today))


def _one(i: "Item", today: Any) -> str:
    """One camp: the day, the news, the camp, one button."""
    x, place, detail = _links(i, today), _place(i.camp), _detail(i, today)
    also = (layout.link("Get your forms ready", x.forms) if x.forms
            else layout.link("The camp's registration page", x.register) if x.register else "")
    # Link the page the date came from, unless a link above already goes there.
    website = (layout.link("the camp's website", x.source) if x.source and x.source != x.register
               else "the camp's website")
    return (_tile(i, today) + "<div style='height:20px;line-height:20px'>&nbsp;</div>" + layout.title(_heading(i, today))
            + f"<p style='margin:0'><strong>{html.escape(_what(i.camp, i.session))}</strong>"
            + (f"<br><span style='color:{layout.MUTED}'>{html.escape(place)}</span>" if place else "") + "</p>"
            + (f"<p style='margin:12px 0 0'>{html.escape(detail)}</p>" if detail else "")
            + layout.button(x.label, x.url)
            + (f"<p style='margin:0 0 16px'>{also}</p>" if also else "")
            + layout.note(f"This date is from {website}. If the site shows a different one, use the camp's."))


def _row(i: "Item", today: Any, first: bool) -> str:
    """One of several camps. Only the most urgent has a button; the rest have a link."""
    x = _links(i, today)
    news = {"Registration is open": "Open now"}.get(_heading(i, today), _heading(i, today).replace("Registration o", "O"))
    if i.kind == "open_now":
        facts = f"{news}. {_detail(i, today)}".strip()
    elif has_time(i.opens_at):
        facts = f"{news} at {_clock(i.opens_at)}."
    else:
        facts = f"{news}. The camp hasn't given a time yet."
    action = layout.button(x.label, x.url) if first else f"<p style='margin:8px 0 6px'>{layout.link(x.label, x.url)}</p>"
    return layout.day_row(
        i.opens_at.astimezone(local_tz()).date(),
        f"<strong>{html.escape(_what(i.camp, i.session))}</strong><br>{html.escape(facts)}{action}"
        f"<span style='font-size:14px'>{layout.link('Stop alerts', x.stop, quiet=True)}</span>",
        open_now=i.kind == "open_now" and not _time_unknown(i, today))


def alert(to: str, items: list["Item"], now: datetime) -> Email:
    today = now.astimezone(local_tz()).date()
    items = _soonest(items)
    checked = "Every date here is from the camp's website. If the camp's website shows a different date, use the camp's."
    text = ("Hi,\n\n" + "\n\n".join(_text(i, today) for i in items) + f"\n\n{checked}\n\nBunkcheck\n\n"
            "You get this because you asked for registration alerts on Bunkcheck.\n")
    if len(items) == 1:
        body, heading = _one(items[0], today), ""
        why = "You asked for alerts about this camp."
        legal = layout.link("Stop alerts for this camp", _links(items[0], today).stop, quiet=True)
    else:
        body = "".join(_row(i, today, n == 0) for n, i in enumerate(items)) + layout.note(
            "Dates are from the camps' websites. If a site shows a different date, use the camp's.")
        heading, why, legal = "Registration dates for your camps", "You asked for alerts about these camps.", ""
    html_ = layout.wrap(body, heading=heading, preheader=line(items[0], today), why=why, legal=legal)
    return Email(to=to, subject=subject(items, today), html=html_, text=text, from_name=layout.BUNKCHECK)

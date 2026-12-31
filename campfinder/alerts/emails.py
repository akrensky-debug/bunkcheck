"""
Registration alert emails to parents. Signed as Bunkcheck. Each one says why it came
("you asked us to tell you") and carries the link that stops it. Camp facts only.
"""

from __future__ import annotations

import html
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
    body = (f"<p>Hi,</p><p>Confirm this address and we'll email you when registration opens for "
            f"<strong>{html.escape(what)}</strong>.</p>"
            + layout.button("Confirm my alerts", link)
            + f"<p style='color:{layout.MUTED};font-size:14px'>If you didn't ask for this, ignore this email. "
            "We won't write again.</p><p>Bunkcheck</p>")
    html_ = layout.wrap(body, preheader=f"Confirm and we'll email you when registration opens for {what}.",
                        why="You get this because someone asked for registration alerts on Bunkcheck with this address.")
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
            return f"{what}: registration opens today. We don't have the time, so check the camp's site.{closes}"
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


def alert(to: str, items: list["Item"], now: datetime) -> Email:
    today = now.astimezone(local_tz()).date()
    items = _soonest(items)
    site = _site()
    text_parts, html_parts = [], []
    for i in items:
        register = i.camp.get("registration_url") or i.source_url
        ready = f"{site}/register/{i.camp['id']}"
        stop = f"{site}/alerts/{i.alert['token']}"
        # Register is the button only once registration is open; before that the camp's form is
        # closed, so the button is getting forms ready and the camp's page is a quiet link.
        register_now = bool(register) and i.kind == "open_now"
        label = "Go to the camp's site" if _time_unknown(i, today) else "Register on the camp's site"
        text_parts.append("\n".join(filter(None, [
            f"- {line(i, today)}",
            f"  {label}: {register}" if register_now else None,
            f"  Get your forms ready: {ready}",
            f"  The camp's registration page: {register}" if register and not register_now else None,
            f"  Stop alerts for {i.camp['name']}: {stop}",
        ])))
        action = (layout.button(label, register) if register_now
                  else layout.button("Get your forms ready", ready))
        quiet = " &nbsp;·&nbsp; ".join(filter(None, [
            layout.link("Get your forms ready", ready) if register_now else None,
            layout.link("The camp's registration page", register) if register and not register_now else None,
            layout.link(f"Stop alerts for {i.camp['name']}", stop, quiet=True),
        ]))
        html_parts.append(layout.box(f"<p style='margin:0 0 8px'>{html.escape(line(i, today))}</p>{action}"
                                     f"<p style='margin:0;font-size:14px'>{quiet}</p>"))
    # The dates lead: the parent opened this to learn when to be ready.
    checked = "Every date here is from the camp's website. If the camp's website shows a different date, use the camp's."
    text = ("Hi,\n\n" + "\n\n".join(text_parts) + f"\n\n{checked}\n\nBunkcheck\n\n"
            "You get this because you asked for registration alerts on Bunkcheck.\n")
    body = ("<p>Hi,</p>" + "".join(html_parts)
            + f"<p style='color:{layout.MUTED};font-size:14px'>{checked}</p><p>Bunkcheck</p>")
    html_ = layout.wrap(body, preheader=line(items[0], today),
                        why="You get this because you asked for registration alerts on Bunkcheck. Each camp above has its own stop link.")
    return Email(to=to, subject=subject(items, today), html=html_, text=text, from_name=layout.BUNKCHECK)

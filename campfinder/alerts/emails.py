"""
Registration alert emails to parents. Signed as Bunkcheck. Each one says why it came
("you asked us to tell you") and carries the link that stops it. Camp facts only.
"""

from __future__ import annotations

import html
from datetime import datetime
from typing import TYPE_CHECKING, Any

from campfinder.booking.service import _fmt_when, local_tz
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


def line(item: "Item", today: Any) -> str:
    what = _what(item.camp, item.session)
    when = _fmt_when(item.opens_at)
    if item.kind == "open_now":
        closes = f" It closes {_fmt_when(item.closes_at)}." if item.closes_at else ""
        return f"{what}: registration is open now.{closes}"
    if item.kind == "opens_soon":
        return f"{what}: registration opens {_day(item.opens_at, today)}, {when}."
    return f"{what}: registration opens {when}. We'll email you again the day before and when it opens."


def subject(items: list["Item"], today: Any) -> str:
    if len(items) > 1:
        return f"{len(items)} camp registration updates"
    i = items[0]
    if i.kind == "open_now":
        return f"Registration is open: {i.camp['name']}"
    if i.kind == "opens_soon":
        return f"Registration opens {_day(i.opens_at, today)}: {i.camp['name']}"
    return f"Registration opens {_fmt_when(i.opens_at).split(' at ')[0]}: {i.camp['name']}"


def alert(to: str, items: list["Item"], now: datetime) -> Email:
    today = now.astimezone(local_tz()).date()
    site = _site()
    text_parts, html_parts = [], []
    for i in items:
        register = i.camp.get("registration_url") or i.source_url
        ready = f"{site}/register/{i.camp['id']}"
        stop = f"{site}/alerts/{i.alert['token']}"
        text_parts.append("\n".join(filter(None, [
            f"- {line(i, today)}",
            f"  Register on the camp's site: {register}" if register else None,
            f"  Get your forms ready: {ready}",
            f"  Stop alerts for {i.camp['name']}: {stop}",
        ])))
        # Register is the button; forms and stop are quieter, so a parent can't tap stop by mistake.
        action = (layout.button("Register on the camp's site", register) if register
                  else layout.button("Get your forms ready", ready))
        quiet = " &nbsp;·&nbsp; ".join(filter(None, [
            layout.link("Get your forms ready", ready) if register else None,
            layout.link(f"Stop alerts for {i.camp['name']}", stop, quiet=True),
        ]))
        html_parts.append(layout.box(f"<p style='margin:0 0 8px'>{html.escape(line(i, today))}</p>{action}"
                                     f"<p style='margin:0;font-size:14px'>{quiet}</p>"))
    # The dates lead: the parent opened this to learn when to be ready.
    checked = "We check these dates against each camp's own site. If they ever differ, the camp's site is right."
    text = ("Hi,\n\n" + "\n\n".join(text_parts) + f"\n\n{checked}\n\nBunkcheck\n\n"
            "You get this because you asked for registration alerts on Bunkcheck.\n")
    body = ("<p>Hi,</p>" + "".join(html_parts)
            + f"<p style='color:{layout.MUTED};font-size:14px'>{checked}</p><p>Bunkcheck</p>")
    html_ = layout.wrap(body, preheader=line(items[0], today),
                        why="You get this because you asked for registration alerts on Bunkcheck. Each camp above has its own stop link.")
    return Email(to=to, subject=subject(items, today), html=html_, text=text, from_name=layout.BUNKCHECK)

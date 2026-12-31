"""
Emails to camp owners. Every one says how to reach a person: reply to it. Plain text and HTML,
the HTML in the shared layout (campfinder/emails/layout.py). The two letters Andrew wrote (the
listing and the season update) come from "Andrew at Bunkcheck"; the rest come from "Bunkcheck"
until he approves their wording (docs/decisions/agents.md, rule 1; issue #198).

Copy is a starting point for Andrew to edit; the facts table is what matters.
"""

from __future__ import annotations

import os
from datetime import date, datetime
from typing import Any

from campfinder.booking.service import has_time, local_tz
from campfinder.config import get_settings
from campfinder.emails import layout
from campfinder.emails.layout import possessive
from campfinder.mailer import Email
from campfinder.owners import outreach

LABELS = {
    "name": "Name", "city": "Town", "state": "State", "camp_type": "Type", "age_min": "Youngest age",
    "age_max": "Oldest age", "grade_min": "Lowest grade", "grade_max": "Highest grade",
    "price_per_week": "Price per week", "website_url": "Website", "registration_url": "Registration page",
}


def _e(v: Any) -> str:
    return str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _signature() -> str:
    """Who signs the camp emails. Andrew chose "Andrew, Founder and Parent" on 11 December 2026;
    OWNER_EMAIL_SIGNATURE overrides it (a newline starts a second line)."""
    return os.environ.get("OWNER_EMAIL_SIGNATURE", "Andrew, Founder and Parent")


def _signature_html() -> str:
    return "<br>".join(_e(line) for line in _signature().split("\n"))


def _reply_to() -> str | None:
    return os.environ.get("OWNER_REPLY_TO") or None


def _site() -> str:
    return get_settings().frontend_url.rstrip("/")


WHY_LISTED = "You get this because {camp} is listed on Bunkcheck."
WHY_REPLIED = "You get this because you wrote to us about {camp}."


def _legal() -> str:
    """The owner letters' footer: who we are, the postal address, and how to stop."""
    return outreach.footer_html()


def upcoming_season(today: date | None = None) -> int:
    today = today or date.today()
    return today.year + 1 if today.month >= 9 else today.year


def _fmt(field: str, value: Any) -> str:
    if field == "price_per_week" and value is not None:
        return f"${value}"
    if field == "camp_type" and value:
        return {"day": "Day camp", "sleepaway": "Sleepaway camp", "specialty": "Specialty program"}.get(value, value)
    return str(value)


def _rows(snapshot: dict[str, Any]) -> list[tuple[str, str]]:
    return [(LABELS[f], _fmt(f, v)) for f, v in snapshot["camp"].items() if v is not None and f in LABELS]


def _session_line(s: dict[str, Any]) -> str:
    """'Week 1: Mon Jul 5 to Fri Jul 9, 2027, $300', the same way the season emails write it."""
    from campfinder.owners.season import session_line  # season imports this module

    return session_line(s)


def _value_html(label: str, value: str) -> str:
    """A fact for the HTML table; a web address becomes a labelled link."""
    if isinstance(value, str) and value.startswith(("http://", "https://")):
        return layout.link(layout.short_url(value), value)
    return _e(value)


def _facts_html(rows: list[tuple[str, str]]) -> str:
    cells = "".join(f"<tr><td style='padding:3px 14px 3px 0;color:{layout.MUTED};vertical-align:top'>{_e(k)}</td>"
                    f"<td style='padding:3px 0'>{_value_html(k, v)}</td></tr>" for k, v in rows)
    return f"<table role='presentation' cellpadding='0' cellspacing='0'>{cells}</table>"


def _sessions_html(sessions: list[Any], line: Any) -> str:
    if not sessions:
        return ""
    return ("<p style='margin:12px 0 4px'><strong>Sessions</strong></p><ul style='margin:0;padding-left:18px'>"
            + "".join(f"<li>{_e(line(s))}</li>" for s in sessions) + "</ul>")


# How the listing email opens: who is writing and that we're new, then plainly what the camp gets
# (decided by Andrew, 29 December 2026; the company is named only in the footer). Each benefit is
# something Bunkcheck does today, and there is no booking fee (docs/PRODUCT.md).
INTRO = ("I'm Andrew, a parent near Providence. I'm building Bunkcheck to help parents find camps and "
         "sign up on time. We're just opening to families, starting in Rhode Island.")
BENEFIT = ("Parents find {camp} on Bunkcheck and sign up with you directly. It's free, with no booking fee "
           "and nothing for you to sign up for.")


def _opening_day(opens_at: datetime) -> str:
    """"March 1, 2027", with the time only when the camp gave one."""
    at = opens_at.astimezone(local_tz())
    day = f"{at:%B} {at.day}, {at.year}"
    return f"{day} at {at:%I:%M %p}".replace(" at 0", " at ") if has_time(at) else day


def _registration(season: int, opens_at: datetime | None, open_now: bool, asked: str) -> tuple[str, str]:
    """(lead, rest). A date we already checked on the camp's site is shown for the owner to
    correct. With no date but a session taking sign-ups, we say it's open. Otherwise we ask."""
    if opens_at is None and open_now:
        return f"We list {season} registration as open now.", "If that's wrong, reply and I'll change it."
    if opens_at is None:
        return f"When does {season} registration open?", f"Reply and we'll tell the parents who ask.{asked}"
    verb = "open since" if opens_at <= datetime.now(opens_at.tzinfo) else "opening"
    return f"We list {season} registration as {verb} {_opening_day(opens_at)}.", "If that's wrong, reply with the right date."


def listing_confirmation(to: str, first_name: str | None, camp: dict[str, Any], snapshot: dict[str, Any],
                         token: str, waiting: int = 0, opens_at: datetime | None = None) -> Email:
    page = f"{_site()}/owners/confirm/{token}"
    camp_url = f"{_site()}/camps/{camp['id']}"
    season = upcoming_season()
    rows, sessions = _rows(snapshot), snapshot["sessions"]
    old = camp.get("season_year") and int(camp["season_year"]) < season
    asked = (f" {waiting} {'family has' if waiting == 1 else 'families have'} asked us to tell them."
             if waiting else "")
    reg_lead, reg_rest = _registration(
        season, opens_at, any(s.get("availability") == "open" and str(s["start_date"]).startswith(str(season))
                              for s in sessions), asked)
    old_note = (f"The dates above are from your {camp['season_year']} season, which is what your website "
                f"shows now. Send {season} dates whenever you have them.") if old else ""

    text = "\n".join([
        f"Hi {first_name or 'there'},", "",
        INTRO, "",
        BENEFIT.format(camp=camp["name"]), "",
        f"We built a listing for {camp['name']} from your website. Here's what it says:", "",
        *[f"  {k}: {v}" for k, v in rows],
        *(["", "  Sessions:", *[f"    {_session_line(s)}" for s in sessions]] if sessions else []),
        *(["", old_note] if old_note else []), "",
        f"See the page: {camp_url}", "",
        f"Is it right? One click tells us: {page}",
        "If anything's off, reply with the fix and I'll change it.", "",
        f"{reg_lead} {reg_rest}", "",
        "If you'd rather not be listed, the same link takes it down.", "",
        f"Thanks,\n{_signature()}",
    ]) + outreach.footer_text()
    body = (
        f"<p>Hi {_e(first_name or 'there')},</p>"
        f"<p>{_e(INTRO)}</p>"
        f"<p>{_e(BENEFIT.format(camp=camp['name']))}</p>"
        f"<p>We built a listing for <strong>{_e(camp['name'])}</strong> from your website. "
        f"Here's what it says:</p>"
        + layout.box(_facts_html(rows) + _sessions_html(sessions, _session_line))
        + (f"<p>{_e(old_note)}</p>" if old_note else "")
        + f"<p><strong>Is it right?</strong> One click tells us.</p>"
        + layout.button("Yes, it's right", page)
        + f"<p>If anything's off, reply with the fix and I'll change it. {layout.link('See the page', camp_url)}.</p>"
        f"<p><strong>{_e(reg_lead)}</strong> {_e(reg_rest)}</p>"
        f"<p style='color:{layout.MUTED}'>If you'd rather not be listed, "
        f"{layout.link('the same link takes it down', page, quiet=True)}.</p>"
        f"<p>Thanks,<br>{_signature_html()}</p>"
    )
    html = layout.wrap(body, preheader=f"We built a listing for {camp['name']} from your website. One click tells us it's right.",
                       why=WHY_LISTED.format(camp=camp["name"]), legal=_legal())
    return Email(to=to, subject=f"Is our listing for {camp['name']} right?",
                 html=html, text=text, reply_to=_reply_to(), from_name=layout.ANDREW)


def listing_confirmed(to: str, camp_name: str) -> Email:
    text = (f"Thank you. {possessive(camp_name)} page now shows \"confirmed by the camp\" with today's date.\n\n"
            "If anything changes (a week fills up, a new session, a new price), reply to any email from us "
            f"and a person will update it.\n\nThanks,\n{_signature()}")
    body = (f"<p>Thank you. <strong>{_e(possessive(camp_name))}</strong> page now shows \"confirmed by the camp\" "
            f"with today's date.</p><p>If anything changes (a week fills up, a new session, a new price), reply to "
            f"any email from us and a person will update it.</p><p>Thanks,<br>{_signature_html()}</p>")
    html = layout.wrap(body, preheader="Parents now see \"confirmed by the camp\" on your page.",
                       why=WHY_REPLIED.format(camp=camp_name))
    return Email(to=to, subject=f"Confirmed: {camp_name}", html=html, text=text, reply_to=_reply_to(),
                 from_name=layout.BUNKCHECK)


def listing_removed(to: str, camp_name: str) -> Email:
    text = (f"{camp_name} is off Bunkcheck. Parents won't see it in search or on our pages.\n\n"
            "If that was a mistake, reply to this email and a person will put it back.\n\n"
            f"Thanks,\n{_signature()}")
    body = (f"<p><strong>{_e(camp_name)}</strong> is off Bunkcheck. Parents won't see it in search or on our "
            f"pages.</p><p>If that was a mistake, reply to this email and a person will put it back.</p>"
            f"<p>Thanks,<br>{_signature_html()}</p>")
    html = layout.wrap(body, preheader=f"{camp_name} is off Bunkcheck.", why=WHY_REPLIED.format(camp=camp_name))
    return Email(to=to, subject=f"Removed: {camp_name}", html=html, text=text, reply_to=_reply_to(),
                 from_name=layout.BUNKCHECK)


def _state(v: dict[str, Any]) -> str:
    left = v.get("spots_available")
    if v.get("availability") == "full":
        return "full"
    if left is not None:
        return f"open, {left} spot{'' if left == 1 else 's'} left"
    return v.get("availability") or "unknown"


def listing_updated(to: str, camp: dict[str, Any], changes: list[dict[str, Any]],
                    sessions: list[dict[str, Any]]) -> Email:
    """'Here is what changed, reply if wrong.' Shows each change in full, before and after, and
    every session as it now stands, because some owners will read this with their own AI."""
    camp_url = f"{_site()}/camps/{camp.get('slug') or camp['id']}"
    changed = [(c["session"], _state(c["before"]), _state(c["after"]), c["quote"]) for c in changes]
    now = [(_session_line(s), _state(s)) for s in sessions]
    text = "\n".join([
        "Hi,", "",
        f"We updated {possessive(camp['name'])} listing from your email:", "",
        *[f"  {name}: was {before}, now {after}   (you wrote: \"{quote}\")" for name, before, after, quote in changed], "",
        "Every session now shows:",
        *[f"  {line} ({state})" for line, state in now], "",
        f"See the page: {camp_url}", "",
        "Is anything wrong? Reply to this email and a person will fix it.", "",
        f"Thanks,\n{_signature()}",
    ])
    body = (
        f"<p>Hi,</p><p>We updated <strong>{_e(possessive(camp['name']))}</strong> listing from your email:</p>"
        + layout.box("<ul style='margin:0;padding-left:18px'>" + "".join(
            f"<li><strong>{_e(n)}</strong>: was {_e(b)}, now <strong>{_e(a)}</strong> "
            f"<span style='color:{layout.MUTED}'>(you wrote: &ldquo;{_e(q)}&rdquo;)</span></li>" for n, b, a, q in changed)
            + "</ul>")
        + "<p style='margin-bottom:4px'><strong>Every session now shows</strong></p><ul style='margin-top:0'>"
        + "".join(f"<li>{_e(line)} ({_e(state)})</li>" for line, state in now)
        + "</ul>" + layout.button("See the page", camp_url)
        + f"<p><strong>Is anything wrong?</strong> Reply to this email and a person will fix it.</p>"
        f"<p>Thanks,<br>{_signature_html()}</p>"
    )
    html = layout.wrap(body, preheader=f"We updated {possessive(camp['name'])} listing from your email.",
                       why=WHY_REPLIED.format(camp=camp["name"]))
    return Email(to=to, subject=f"Updated: {camp['name']}", html=html, text=text, reply_to=_reply_to(),
                 from_name=layout.BUNKCHECK)


# ---------------------------------------------------------------------------
# The season update: "send us 2027"
# ---------------------------------------------------------------------------

def _day(d: date) -> str:
    return f"{d:%a %b} {d.day}"


def _nice_session(s: dict[str, Any]) -> str:
    """'Week 1: Mon Jun 29 to Fri Jul 3, 2026, $325'."""
    start, end = date.fromisoformat(str(s["start_date"])[:10]), date.fromisoformat(str(s["end_date"])[:10])
    price = s.get("price")
    cost = f", ${float(price):,.0f}" if price is not None else ""
    when = f"{_day(start)} to {_day(end)}, {end.year}{cost}"
    return f"{s['name']}: {when}" if s.get("name") else when


def season_update_request(to: str, first_name: str | None, camp: dict[str, Any], snapshot: dict[str, Any],
                          token: str, season: int, waiting: int = 0) -> Email:
    """The 'your {season} update' email. Shows what we have, labeled with the season it's from,
    and asks for three facts. The form is one way to answer; a reply in plain words is the other."""
    page = f"{_site()}/owners/update/{token}"
    shown = camp.get("season_year")
    label = f"your {shown} season" if shown else "your listing"
    rows = [(k, v) for k, v in _rows(snapshot) if k != LABELS["price_per_week"]]
    price = snapshot["camp"].get("price_per_week")
    if price is not None:
        rows.append((f"Price per week{f' ({shown})' if shown else ''}", f"${price}"))
    sessions = [_nice_session(s) for s in snapshot["sessions"]]
    asked = (f"{waiting} {'family has' if waiting == 1 else 'families have'} asked us to email them "
             f"the day your registration opens.") if waiting else ""
    if shown and int(shown) >= season:
        opener = (f"Parents are planning summer {season}. Bunkcheck shows {season} dates for {camp['name']} "
                  f"that we read on your website. Can you check them and fill in what's missing?")
    else:
        opener = (f"Parents are planning summer {season}, and Bunkcheck still shows {camp['name']}'s "
                  f"{shown or 'last'} season. Can you send us {season}?")
    asks = [f"Your {season} session dates", f"Your {season} price per week",
            f"The day {season} registration opens"]
    example = f"Same weeks as last year, $295 a week, registration opens January 15."

    text = "\n".join([
        f"Hi {first_name or 'there'},", "",
        opener, "",
        *[f"  {i}. {a}" for i, a in enumerate(asks, 1)], "",
        f"The form takes about two minutes. It starts with last year's weeks moved to {season}, so you may "
        f"only need to check them: {page}", "",
        f"Or reply to this email in your own words, for example: \"{example}\"", "",
        "Not decided yet? Send what you have." + (f" {asked}" if asked else ""), "",
        f"What we show now, from {label}:", "",
        *[f"  {k}: {v}" for k, v in rows],
        *(["", "  Sessions:", *[f"    {line}" for line in sessions]] if sessions else []), "",
        "What you send goes on your page as confirmed by the camp, with the date. We'll email you back "
        "exactly what changed, and a person reads every reply.", "",
        "No login, no fee to be listed. If you'd rather not be listed, reply and let us know.", "",
        f"Thanks,\n{_signature()}",
    ]) + outreach.footer_text()
    html = (
        f"<p>Hi {_e(first_name or 'there')},</p>"
        f"<p>{_e(opener)}</p>"
        "<ol>" + "".join(f"<li>{_e(a)}</li>" for a in asks) + "</ol>"
        + layout.button(f"Send {season} on the form", page) +
        f"<p>It takes about two minutes and starts with last year's weeks moved to {season}, so you may only "
        f"need to check them.</p>"
        f"<p>Or reply to this email in your own words, for example: &ldquo;{_e(example)}&rdquo;</p>"
        f"<p>Not decided yet? Send what you have.{(' ' + _e(asked)) if asked else ''}</p>"
        f"<p style='margin-bottom:4px'><strong>What we show now, from {_e(label)}</strong></p>"
        + layout.box(_facts_html(rows) + _sessions_html(sessions, str)) +
        "<p>What you send goes on your page as confirmed by the camp, with the date. We'll email you back "
        "exactly what changed, and a person reads every reply.</p>"
        f"<p style='color:{layout.MUTED}'>No login, no fee to be listed. If you'd rather not be listed, reply and let us know.</p>"
        f"<p>Thanks,<br>{_signature_html()}</p>"
    )
    html = layout.wrap(html, preheader=opener, why=WHY_LISTED.format(camp=camp["name"]), legal=_legal())
    return Email(to=to, subject=f"{camp['name']}: your {season} dates, price and registration day",
                 html=html, text=text, reply_to=_reply_to(), from_name=layout.ANDREW)


def season_updated(to: str, camp: dict[str, Any], season: int, applied: dict[str, Any],
                   question: dict[str, Any] | None = None, availability: list[dict[str, Any]] | None = None) -> Email:
    """'Here is what changed, reply if wrong.' Every change in full, before and after, and the
    listing as it now stands, because some owners will read this with their own AI. With a
    question: the dates "same weeks as last year" would mean, for the owner to check."""
    camp_url = f"{_site()}/camps/{camp.get('slug') or camp['id']}"

    def lines(v: Any) -> list[str]:
        if v is None:
            return ["(nothing)"]
        return [str(x) for x in v] if isinstance(v, list) else [str(v)]

    words = {"dates": f"{season} dates", "price": f"{season} price", "registration": "the registration day"}
    not_set = [words[n] for n in applied.get("not_set") or []]
    text_parts, html_parts = [], []
    for c in applied["changes"]:
        said = f"   (you wrote: \"{c['quote']}\")" if c.get("quote") else ""
        text_parts.append(f"{c['what']}{said}\n  Before:\n" + "\n".join(f"    {x}" for x in lines(c["before"]))
                          + "\n  Now:\n" + "\n".join(f"    {x}" for x in lines(c["after"])))
        cell = f"vertical-align:top;padding-right:12px;color:{layout.MUTED}"
        html_parts.append(
            f"<p style='margin-bottom:4px'><strong>{_e(c['what'])}</strong>"
            + (f" <span style='color:{layout.MUTED}'>(you wrote: &ldquo;{_e(c['quote'])}&rdquo;)</span>" if c.get("quote") else "")
            + "</p>" + layout.box(
                f"<table role='presentation' cellpadding='0' cellspacing='0'><tr><td style='{cell}'>Before</td><td>"
                + "<br>".join(_e(x) for x in lines(c["before"])) + f"</td></tr><tr><td style='{cell}'>Now</td><td><strong>"
                + "<br>".join(_e(x) for x in lines(c["after"])) + "</strong></td></tr></table>"))
    now = ["Sessions:" if applied["sessions_now"] else "Sessions: none listed",
           *[f"  {s}" for s in applied["sessions_now"]],
           f"Price per week: {applied.get('price_now') or 'not listed'}",
           f"Registration opens: {applied.get('registration_now') or 'not listed yet'}"]
    tail = []
    if not_set:
        tail.append(f"You said {_and(not_set)} {'isn' if len(not_set) == 1 else 'aren'}'t set yet. Reply when "
                    f"{'it is' if len(not_set) == 1 else 'they are'} and we'll add {'it' if len(not_set) == 1 else 'them'}.")
    tail += (applied.get("held") or []) + (applied.get("skipped") or [])
    if applied.get("camp_verified"):
        tail.append("Your page now shows \"confirmed by the camp\" with today's date.")

    for c in availability or []:
        said = f"   (you wrote: \"{c['quote']}\")" if c.get("quote") else ""
        text_parts.append(f"{c['session']}: {_state(c['before'])} -> {_state(c['after'])}{said}")
        html_parts.append(f"<p><strong>{_e(c['session'])}</strong>: {_e(_state(c['before']))} &rarr; "
                          f"<strong>{_e(_state(c['after']))}</strong></p>")
    changed = applied["changes"] or availability
    if question:
        ask_text = [f"One question about your {season} dates. You wrote: \"{question.get('quote') or 'same as last year'}\". "
                    f"{question['why']} Here is what last year's weeks moved to the same weekdays in {season} would be:",
                    *[f"  {x}" for x in question["lines"]], *[f"  Note: {n}" for n in question.get("notes") or []],
                    "Reply \"yes\" if these are right, or send the right dates. We haven't put them on your listing yet."]
    intro = (f"We updated {possessive(camp['name'])} listing from what you sent:" if changed
             else f"Thanks for your reply about {camp['name']}.")
    text = "\n".join([
        "Hi,", "", intro, "", *(["\n\n".join(text_parts), ""] if text_parts else []),
        *([*ask_text, ""] if question else []),
        "Your listing now shows:", *[f"  {x}" for x in now], "",
        *([*tail, ""] if tail else []),
        f"See the page: {camp_url}", "",
        "Is anything wrong? Reply to this email and a person will fix it.", "",
        f"Thanks,\n{_signature()}",
    ])
    html = (
        f"<p>Hi,</p><p>{_e(intro)}</p>" + "".join(html_parts)
        + ((f"<p><strong>One question about your {season} dates.</strong> You wrote: &ldquo;"
            f"{_e(question.get('quote') or 'same as last year')}&rdquo;. {_e(question['why'])} Here is what last "
            f"year's weeks moved to the same weekdays in {season} would be:</p><ul>"
            + "".join(f"<li>{_e(x)}</li>" for x in question["lines"]) + "</ul>"
            + "".join(f"<p style='color:#8a5a00'>{_e(n)}</p>" for n in question.get("notes") or [])
            + "<p>Reply &ldquo;yes&rdquo; if these are right, or send the right dates. We haven't put them on "
              "your listing yet.</p>") if question else "")
        + "<p style='margin-bottom:4px'><strong>Your listing now shows</strong></p><ul style='margin-top:0'>"
        + "".join(f"<li>{_e(x.strip())}</li>" for x in now if x.strip()) + "</ul>"
        + "".join(f"<p>{_e(t)}</p>" for t in tail)
        + layout.button("See the page", camp_url)
        + "<p><strong>Is anything wrong?</strong> Reply to this email and a person will fix it.</p>"
        f"<p>Thanks,<br>{_signature_html()}</p>"
    )
    subject = (f"One question about your {season} dates: {camp['name']}" if question
               else f"Updated for {season}: {camp['name']}")
    preheader = (f"One question about your {season} dates. Reply yes, or send the right ones." if question
                 else f"Your {season} listing is live on Bunkcheck. Reply if anything is wrong." if changed
                 else intro)
    html = layout.wrap(html, preheader=preheader, why=WHY_REPLIED.format(camp=camp["name"]))
    return Email(to=to, subject=subject, html=html, text=text, reply_to=_reply_to(), from_name=layout.BUNKCHECK)


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

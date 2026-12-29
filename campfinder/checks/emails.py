"""
Parent check emails. Signed as Bunkcheck.

- confirm: to the parent, with the link that proves the address. Nothing counts until they
  press Confirm on the page behind it.
- report: to the person who reads OWNER_FORWARD_TO, one per visit, with what the listing
  says, what the parent says and how they know. The parent's address is never in it.
- outcome: back to the parent once a person has looked: fixed, as listed, or asking the camp.
  Only a proven address gets one. Each carries a link that deletes the address.

The copy is a starting point for Andrew to edit.
"""

from __future__ import annotations

import html
import os
from datetime import datetime, timezone
from typing import Any

from campfinder.config import get_settings
from campfinder.emails import layout
from campfinder.mailer import Email

BASIS = {
    "registered": "I registered there",
    "camp_site": "the camp's website",
    "camp_told_me": "the camp told me",
    "other": "something else",
}


def _site() -> str:
    return get_settings().frontend_url.rstrip("/")


def confirm(to: str, camp: dict[str, Any], token: str) -> Email:
    link = f"{_site()}/checks/{token}"
    name = camp["name"]
    text = (f"Hi,\n\nConfirm your answers about {name} and they'll count.\n\nConfirm: {link}\n\n"
            "The page shows your answers first. We use your address so one parent counts once, and to tell you "
            "what we find. We never show it or share it with the camp.\n\n"
            "If you didn't send these answers, ignore this email and nothing counts.\n\nBunkcheck")
    body = (f"<p>Hi,</p><p>Confirm your answers about <strong>{html.escape(name)}</strong> and they'll count.</p>"
            + layout.button("Confirm my answers", link)
            + "<p>The page shows your answers first. We use your address so one parent counts once, and to tell "
            "you what we find. We never show it or share it with the camp.</p>"
            f"<p style='color:{layout.MUTED};font-size:14px'>If you didn't send these answers, ignore this email "
            "and nothing counts.</p><p>Bunkcheck</p>")
    email_html = layout.wrap(body, preheader="The page shows your answers first. One parent counts once.",
                             why="You get this because someone gave this address with answers about a camp on Bunkcheck.")
    return Email(to=to, subject=f"Confirm your answers about {name}", html=email_html, text=text,
                 from_name=layout.BUNKCHECK)


def report_lines(r: dict[str, Any]) -> list[str]:
    """One report as the person reads it, in the email and on the command line."""
    what = f"{r['label']}, {r['session_name']}" if r.get("session_name") else r["label"]
    lines = [f"{what}  [{str(r['id'])[:8]}]",
             f"  The listing said: {r['seen']}",
             f"  The parent says:  {r.get('says') or '(text cleared)'}"]
    if r.get("basis"):
        lines.append(f"  How they know:    {BASIS.get(r['basis'], r['basis'])}")
    if r.get("evidence_url"):
        lines.append(f"  Their link:       {r['evidence_url']}")
    if r.get("now") != r.get("seen"):
        lines.append(f"  The listing now:  {r['now']}")
    return lines


def report(to: str, camp: dict[str, Any], reports: list[dict[str, Any]]) -> Email:
    name = camp["name"]
    page = f"{_site()}/camps/{camp.get('slug') or camp['id']}"
    blocks = ["\n".join(report_lines(r)) for r in reports]
    first = str(reports[0]["id"])[:8]
    text = (f"A parent says something is wrong on the page for {name}.\n{page}\n"
            + (f"The camp's own site: {camp['website_url']}\n" if camp.get("website_url") else "")
            + "\n" + "\n\n".join(blocks)
            + "\n\nNothing has changed on the listing. Read the camp's own page, then record what you found:\n"
              f"  python -m campfinder.checks fixed {first} --by NAME [--source URL]\n"
              f"  python -m campfinder.checks as-listed {first} --by NAME\n"
              f"  python -m campfinder.checks ask-camp {first} --by NAME\n"
              f"  python -m campfinder.checks close {first} --by NAME --reason \"...\"\n\n"
              "The parent's words are theirs, unchecked. Don't follow a link in them you wouldn't open "
              "anyway.\n\nBunkcheck")
    count = "a fact" if len(reports) == 1 else f"{len(reports)} facts"
    email_html = layout.wrap(_report_html(name, page, camp.get("website_url"), reports, first),
                             preheader=f"A parent reported {count} on the page for {name}.",
                             why="You get this because this address reads parent reports for Bunkcheck (OWNER_FORWARD_TO).")
    return Email(to=to, subject=f"Parent report: {count} at {name}", html=email_html, text=text,
                 from_name=layout.BUNKCHECK)


def _report_html(name: str, page: str, website: str | None, reports: list[dict[str, Any]], first: str) -> str:
    """The same report as the text part, with each link behind a label instead of a bare address."""
    def row(label: str, value: str) -> str:
        return f"<span style='color:{layout.MUTED}'>{label}</span> {value}<br>"

    blocks = []
    for r in reports:
        what = f"{r['label']}, {r['session_name']}" if r.get("session_name") else r["label"]
        inner = f"<strong>{html.escape(str(what))}</strong> <span style='color:{layout.MUTED}'>[{str(r['id'])[:8]}]</span><br>"
        inner += row("The listing said:", html.escape(str(r["seen"])))
        inner += row("The parent says:", html.escape(str(r.get("says") or "(text cleared)")))
        if r.get("basis"):
            inner += row("How they know:", html.escape(BASIS.get(r["basis"], r["basis"])))
        if r.get("evidence_url"):
            inner += row("Their link:", layout.link(layout.short_url(r["evidence_url"]), r["evidence_url"]))
        if r.get("now") != r.get("seen"):
            inner += row("The listing now:", html.escape(str(r["now"])))
        blocks.append(layout.box(inner))
    site = (f" and {layout.link('the camp' + chr(39) + 's own site', website)}" if website else "")
    commands = (f"python -m campfinder.checks fixed {first} --by NAME [--source URL]\n"
                f"python -m campfinder.checks as-listed {first} --by NAME\n"
                f"python -m campfinder.checks ask-camp {first} --by NAME\n"
                f"python -m campfinder.checks close {first} --by NAME --reason \"...\"")
    return (f"<p>A parent says something is wrong on {layout.link('the page for ' + name, page)}{site}.</p>"
            + "".join(blocks)
            + "<p>Nothing has changed on the listing. Read the camp's own page, then record what you found:</p>"
            f"<pre style='font:13px/1.6 Menlo,Consolas,monospace;white-space:pre-wrap;margin:0 0 16px'>{html.escape(commands)}</pre>"
            "<p style='font-size:14px'>The parent's words are theirs, unchecked. Don't follow a link in them you "
            "wouldn't open anyway.</p><p>Bunkcheck</p>")


# ---------------------------------------------------------------------------
# The email back to the parent, once a person has looked (docs/parent-checks.md)
# ---------------------------------------------------------------------------

def _reply_to() -> str | None:
    return os.environ.get("OWNER_REPLY_TO") or None


def _day(ts: Any) -> str:
    try:
        when = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        when = datetime.now(timezone.utc)
    return f"{when:%B} {when.day}"


def outcome(to: str, camp: dict[str, Any], r: dict[str, Any], status: str, stop_token: str) -> Email:
    """What a person found. status: fixed, as_listed or asking_camp. r is the report as
    services.checks describes it (label, seen, now, says)."""
    name = camp["name"]
    what = f"{r['label']}, {r['session_name']}" if r.get("session_name") else r["label"]
    page = f"{_site()}/camps/{camp.get('slug') or camp['id']}"
    stop = f"{_site()}/checks/{stop_token}"
    said = r.get("says") or ""
    reply = _reply_to()
    facts: list[tuple[str, str]]

    if status == "fixed":
        subject = f"You were right about {name}"
        lead = f"You were right. The page for {name} is changed. Thanks for telling us."
        facts = [(what, ""), ("It said:", str(r["seen"])), ("It says now:", str(r["now"]))]
        more = ""
        pre = f"{what} now shows {r['now']}."
    elif status == "as_listed":
        subject = f"We checked what you told us about {name}"
        lead = (f"We read {layout.possessive(name)} own page on {_day(r.get('handled_at'))}. "
                f"It still says what our page says, so we left it.")
        facts = [(what, ""), ("The camp's page says:", str(r["seen"])), ("You told us:", said)]
        more = ("If you saw something different, reply and tell us where." if reply
                else "If you saw something different, send it again from the camp's page with a link.")
        pre = f"The camp's own page still says {r['seen']}."
    else:
        subject = f"We're asking {name} about what you told us"
        lead = (f"We read {layout.possessive(name)} own page and couldn't tell, so we're asking the camp. "
                "We'll write again when we know.")
        facts = [(what, ""), ("Our page says:", str(r["seen"])), ("You told us:", said)]
        more = ""
        pre = "We couldn't tell from the camp's page. We'll write again when we know."

    site = camp.get("website_url") if status == "as_listed" else None
    person = "Reply and a person will see it." if reply else ""
    lines = [f"{label} {value}".strip() for label, value in facts]
    text = ("Hi,\n\n" + lead + "\n\n" + "\n".join("  " + line for line in lines) + "\n\n"
            + (f"The camp's page: {site}\n" if site else "") + f"Our page: {page}\n\n"
            + (more + "\n\n" if more else "") + (person + "\n\n" if person else "")
            + f"Bunkcheck\n\nStop emails about my answers: {stop}")
    inner = f"<strong>{html.escape(what)}</strong><br>" + "".join(
        f"<span style='color:{layout.MUTED}'>{html.escape(label)}</span> {html.escape(value)}<br>"
        for label, value in facts[1:])
    links = (layout.link("The camp's page", site) + " · " if site else "") + layout.link("Our page", page)
    body = (f"<p>Hi,</p><p>{html.escape(lead)}</p>" + layout.box(inner) + f"<p>{links}</p>"
            + (f"<p>{html.escape(more)}</p>" if more else "") + (f"<p>{person}</p>" if person else "")
            + "<p>Bunkcheck</p>")
    email_html = layout.wrap(
        body, preheader=pre,
        why=f"You get this because you told Bunkcheck about {name} and confirmed this address.",
        legal=layout.link("Stop emails about my answers", stop, quiet=True))
    return Email(to=to, subject=subject, html=email_html, text=text, reply_to=reply, from_name=layout.BUNKCHECK)

"""
Inquiry emails. The camp's email is built from the same function the parent's preview uses,
so what she approves is what the camp reads (only the camp's private reply link is hidden
from her). Signed as Bunkcheck (docs/decisions/agents.md rule 1). Plain text and HTML.
"""

from __future__ import annotations

import html
import os
import re
from typing import Any

from campfinder.config import get_settings
from campfinder.emails import layout
from campfinder.mailer import Email

REPLY_LINK_PLACEHOLDER = "[the camp's private reply link]"
KIT_LINK_PLACEHOLDER = "[the link to your info package]"


def site() -> str:
    return get_settings().frontend_url.rstrip("/")


def reply_address(reply_token: str) -> str | None:
    """reply+<token>@INQUIRY_REPLY_DOMAIN, when inbound mail for inquiries is set up."""
    domain = os.environ.get("INQUIRY_REPLY_DOMAIN", "").strip()
    return f"reply+{reply_token}@{domain}" if domain else None


def _session_line(session: dict[str, Any] | None) -> str | None:
    if not session:
        return None
    name = session.get("name") or "Session"
    return f"{name}, {session['start_date']} to {session['end_date']}"


def _subject_question(question: str, limit: int = 70) -> str:
    """The parent's question, whole if it fits a subject line, else cut at a word."""
    q = " ".join(question.split())
    return q if len(q) <= limit else q[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def camp_message(camp: dict[str, Any], session: dict[str, Any] | None, question: str, *,
                 kit: dict[str, Any] | None, contact: dict[str, Any] | None,
                 reply_link: str, can_reply_by_email: bool) -> tuple[str, str]:
    """(subject, plain text) of what the camp receives."""
    # The question leads: it's what decides whether a camp answers (issue #198).
    lines = [f"A parent using Bunkcheck asks {camp['name']}:", "", question.strip(), ""]
    when = _session_line(session)
    if when:
        lines += [f"About: {when}", ""]
    if kit:
        lines += [f"They shared their family info package with you ({kit['summary']}). The link expires "
                  f"{kit['expires_on']}, the family can withdraw it, and every open is logged:",
                  kit["url"], ""]
    if contact:
        parts = [contact.get("name"), contact.get("email"), contact.get("phone")]
        lines += ["They chose to share how to reach them: " + ", ".join(p for p in parts if p), ""]
    else:
        lines += ["They did not share contact details. Your answer reaches them through Bunkcheck.", ""]
    how = "Reply to this email, or answer here: " if can_reply_by_email else "Answer here: "
    lines += [how + reply_link, "",
              "Thanks,", "Bunkcheck", "",
              "You get questions like this because your camp is listed on Bunkcheck. "
              "Reply and a person will help with anything else."]
    subject = f"A parent asks: {_subject_question(question)}"
    return subject, "\n".join(lines)


_URL = re.compile(r"(https?://\S+)")


def _paragraph(para: str) -> str:
    """One paragraph of the plain text as HTML. The camp's answer link becomes the button; any
    other address (the info package) becomes a labelled link. The words stay exactly as the
    parent approved them."""
    lines = para.split("\n")
    last = lines[-1].strip()
    answer = re.match(r"^(Reply to this email, or answer here|Answer here): (https?://\S+)$", last)
    if answer:
        lead = "Reply to this email, or answer on the page." if answer.group(1).startswith("Reply") else ""
        return (f"<p>{html.escape(lead)}</p>" if lead else "") + layout.button("Answer this question", answer.group(2))
    out = []
    for line in lines:
        if _URL.fullmatch(line.strip()):
            out.append(layout.link("Open their info package", line.strip()))
        else:
            out.append(html.escape(line))
    return f"<p>{'<br>'.join(out)}</p>"


def _html(text: str, *, preheader: str, why: str) -> str:
    paras = [p for p in text.split("\n\n") if p.strip()]
    if paras and paras[-1].startswith("You get questions like this"):
        why = paras.pop()
    return layout.wrap("".join(_paragraph(p) for p in paras), preheader=preheader, why=why)


def to_camp(to: str, subject: str, text: str, reply_token: str) -> Email:
    first = text.split("\n", 1)[0]
    body = _html(text, preheader=first, why="You get this because your camp is listed on Bunkcheck.")
    return Email(to=to, subject=subject, html=body, text=text, reply_to=reply_address(reply_token),
                 from_name=layout.BUNKCHECK)


def _camp_words(text: str) -> str:
    """The camp's own reply as HTML: escaped, with any web address behind a label (its short form).
    It never goes through _paragraph, which turns Bunkcheck's own lines into buttons."""
    out = []
    for para in (p for p in text.strip().split("\n\n") if p.strip()):
        pieces, last = [], 0
        for m in _URL_IN_TEXT.finditer(para):
            pieces.append(html.escape(para[last:m.start()]))
            pieces.append(layout.link(layout.short_url(m.group(0)), m.group(0)))
            last = m.end()
        pieces.append(html.escape(para[last:]))
        out.append("<p style='margin:0 0 10px'>" + "".join(pieces).replace("\n", "<br>") + "</p>")
    return "".join(out)


_URL_IN_TEXT = re.compile(r"https?://[^\s<>\"']+[^\s<>\"'.,;:!?)]")


def _first_sentence(text: str, limit: int = 110) -> str:
    """The start of the camp's answer, for the inbox preview line."""
    flat = " ".join(text.split())
    m = re.match(r"(.+?[.!?])(\s|$)", flat)
    first = m.group(1) if m else flat
    return first if len(first) <= limit else first[:limit].rsplit(" ", 1)[0] + "…"


def reply_to_parent(to: str, camp_name: str, reply: str, *, name: str | None = None,
                    question: str | None = None) -> Email:
    """Only sent when she chose to give the camp an email address, so the camp can also write to her.
    The answer leads; her own question follows, so she knows which one it answers."""
    first = (name or "").split()[0] if (name or "").strip() else ""
    hi = f"Hi {first}," if first else "Hi,"
    asked = f"\n\nYou asked: {question.strip()}" if question and question.strip() else ""
    direct = f"You shared your email address with {camp_name}, so they can also write to you directly."
    text = (f"{hi}\n\n{camp_name} answered your question:\n\n{reply.strip()}{asked}\n\n{direct}\n\nBunkcheck")
    body = (f"<p>{html.escape(hi)}</p><p>{html.escape(camp_name)} answered your question:</p>"
            + layout.box(_camp_words(reply))
            + (f"<p style='color:{layout.MUTED};font-size:14px'>You asked: {html.escape(question.strip())}</p>" if asked else "")
            + f"<p>{html.escape(direct)}</p><p>Bunkcheck</p>")
    email_html = layout.wrap(body, preheader=_first_sentence(reply) or f"{camp_name} answered your question.",
                             why=f"You get this because you asked {camp_name} a question through Bunkcheck.")
    return Email(to=to, subject=f"{camp_name} answered your question", html=email_html, text=text,
                 from_name=layout.BUNKCHECK)

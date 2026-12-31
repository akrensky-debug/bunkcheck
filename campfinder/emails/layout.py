"""The shared email layout (first approved 3 December 2026; redesigned 31 December 2026).

Every email Bunkcheck sends wraps its body in `wrap()`: the logo and name on top, one white card on
the site's paper color, and a footer that says why the email came. To a parent, the news is a
`heading`, a registration day is a `date_tile()`, and the one action is a `button()`. No "Hi,", no
sign-off and no box inside the card: hairlines and space do that work. Letters from Andrew to camps
keep their greeting and have no heading.

Tables and inline styles, because that is what Gmail, Outlook and Apple Mail all render. The site's
two typefaces load where the mail app allows it (Apple Mail); everywhere else the system font does
the job. The one image is the logo, so a blocked image costs nothing.

Each email keeps its plain-text part, written by its own builder. tests/conftest.py checks every
email the test suite builds against this layout.
"""

from __future__ import annotations

from datetime import date
from html import escape

# The site's own tokens (frontend/app/globals.css). One meaning per color: yellow is a day that
# needs her, green is open to her, amber is late.
PAPER, CARD, INK, MUTED, LINE = "#F7F5F0", "#FFFFFF", "#14213D", "#565E70", "#E6E1D6"
NEEDS, GO, GO_SOFT, CAUTION = "#F5D96B", "#0E7556", "#D3EBE1", "#964D09"
_SYSTEM = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
FONT = f"'Atkinson Hyperlegible Next',{_SYSTEM}"
DISPLAY = f"Figtree,{_SYSTEM}"
_FONTS = "https://www.bunkcheck.ai/fonts"
_STYLE = "".join(
    f"@font-face{{font-family:'{family}';font-weight:{weight};src:url({_FONTS}/{file}) format('woff2')}}"
    for family, weight, file in (
        ("Figtree", "700 800", "figtree-latin.woff2"),
        ("Atkinson Hyperlegible Next", "400", "atkinson-hyperlegible-next-latin-400-normal.woff2"),
        ("Atkinson Hyperlegible Next", "600 700", "atkinson-hyperlegible-next-latin-700-normal.woff2"))
) + "@media(max-width:480px){.card{padding:28px 24px 12px!important}}"
LOGO = "https://www.bunkcheck.ai/icon.png"
MARK = "bunkcheck-layout"  # a comment in every email, so tests can tell the layout is there

# Sender names. Andrew's name goes only on mail he wrote or approved (docs/decisions/agents.md,
# rule 1); camp emails move to ANDREW as he approves their wording (#198).
ANDREW = "Andrew at Bunkcheck"
BUNKCHECK = "Bunkcheck"


def button(label: str, url: str) -> str:
    """The one action that matters in an email."""
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:24px 0"><tr>'
            f'<td style="border-radius:999px;background:{INK}"><a href="{escape(url)}" '
            f'style="display:inline-block;padding:16px 24px;white-space:nowrap;font:700 16px/1 {FONT};color:#FFFFFF;'
            f'text-decoration:none;border-radius:999px">{escape(label)}</a></td></tr></table>')


def title(text: str) -> str:
    """The news, as the headline: what happened, in a few words."""
    return (f'<h1 style="margin:0 0 12px;font:800 28px/1.15 {DISPLAY};letter-spacing:-0.02em;color:{INK}">'
            f'{escape(text)}</h1>')


def note(inner: str) -> str:
    """Small print under the action. `inner` is HTML."""
    return f'<p style="margin:0 0 16px;font-size:14px;line-height:1.5;color:{MUTED}">{inner}</p>'


def date_tile(day: date, *, open_now: bool = False, small: bool = False) -> str:
    """A calendar day, our signature. Yellow is a day that needs her; green is open to her now.
    The words beside it always say which, so color is never the only signal."""
    width, number = (52, 22) if small else (68, 30)
    fill, ink = (GO_SOFT, GO) if open_now else (NEEDS, INK)
    label = f"font:700 {11 if small else 13}px/1.2 {FONT};color:{ink}"
    return (f'<table role="presentation" width="{width}" cellpadding="0" cellspacing="0" style="width:{width}px">'
            f'<tr><td align="center" style="background:{fill};border-radius:{10 if small else 14}px;'
            f'padding:{7 if small else 10}px 0;{label}">{day:%b}<br>'
            f'<span style="font:800 {number}px/1.1 {DISPLAY};letter-spacing:-0.02em;color:{ink}">{day.day}</span><br>'
            f'{day:%a}</td></tr></table>')


def link(label: str, url: str, *, quiet: bool = False) -> str:
    """Any other link: a readable label, never the bare address."""
    return f'<a href="{escape(url)}" style="color:{MUTED if quiet else INK}">{escape(label)}</a>'


def day_row(day: date, inner: str, *, open_now: bool = False) -> str:
    """One of several dates: the small tile, then what happens that day. `inner` is HTML."""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-top:1px solid {LINE}">'
            f'<tr><td width="68" valign="top" style="padding:20px 0">{date_tile(day, open_now=open_now, small=True)}</td>'
            f'<td valign="top" style="padding:18px 0 20px;font:16px/1.45 {FONT};color:{INK}">{inner}</td></tr></table>')


def box(inner: str) -> str:
    """Facts set apart by hairlines: a listing, a camp's answer, before and after."""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:4px 0 20px">'
            f'<tr><td style="border-top:1px solid {LINE};border-bottom:1px solid {LINE};padding:16px 0;'
            f'font:16px/1.55 {FONT};color:{INK}">{inner}</td></tr></table>')


def possessive(name: str) -> str:
    """"Lakeside Arts'" and "Riverside Soccer's"."""
    return f"{name}'" if name.endswith("s") else f"{name}'s"


def short_url(url: str) -> str:
    """A link label for a camp's own site: the address without the scheme or a trailing slash."""
    return url.split("://", 1)[-1].rstrip("/")


def wrap(body: str, *, preheader: str, why: str, legal: str = "", heading: str = "") -> str:
    """The whole email around `body`.

    preheader: the line inboxes show after the subject; the first useful sentence.
    why: plain text, why this email came to this address.
    heading: the news, for emails to parents; leave it out of a letter.
    legal: optional HTML lines under it (the owner emails' postal address and "reply stop").
    """
    # Mail apps give the first paragraph a top margin the card's padding already covers.
    if not heading and body.startswith("<p>"):
        body = '<p style="margin-top:0">' + body[3:]
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light only">
<!-- {MARK} --><style>{_STYLE}</style></head>
<body style="margin:0;padding:0;background:{PAPER}">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{escape(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{PAPER}"><tr><td align="center" style="padding:24px 12px 32px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px">
<tr><td style="padding:0 0 16px 4px"><table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td><img src="{LOGO}" width="24" height="24" alt="" style="display:block;border-radius:6px"></td>
<td style="padding-left:8px;font:800 16px/1 {DISPLAY};color:{INK};letter-spacing:-0.01em">Bunkcheck</td></tr></table></td></tr>
<tr><td class="card" style="background:{CARD};border-radius:20px;padding:36px 36px 20px;font:17px/1.5 {FONT};color:{INK}">{title(heading) if heading else ""}{body}</td></tr>
<tr><td style="padding:20px 4px 0;font:13px/1.55 {FONT};color:{MUTED}">{escape(why)}{"<br>" + legal if legal else ""}<br>Bunkcheck, Providence, Rhode Island. <a href="https://www.bunkcheck.ai/privacy" style="color:{MUTED}">Privacy</a></td></tr>
</table></td></tr></table></body></html>'''

"""The shared email layout: a plain letter with a light brand (approved by Andrew, 3 December 2026).

Every email Bunkcheck sends wraps its body in `wrap()`: the logo and name on top, a white card on
the site's paper color, and a footer that says why the email came. The one action that matters
is a `button()`; other links stay quiet. Tables and inline styles only, because that is what
Gmail, Outlook and Apple Mail all render; 560 px wide; the one image is the 28 px logo, so a
blocked image costs nothing.

Each email keeps its plain-text part, written by its own builder. tests/conftest.py checks every
email the test suite builds against this layout.
"""

from __future__ import annotations

from html import escape

# The site's own tokens (frontend/app/globals.css): paper, surface, ink, muted, and a hairline.
PAPER, CARD, INK, MUTED, LINE = "#F7F5F0", "#FFFFFF", "#14213D", "#565E70", "#E6E1D6"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
LOGO = "https://www.bunkcheck.ai/icon.png"
MARK = "bunkcheck-layout"  # a comment in every email, so tests can tell the layout is there

# Sender names. Andrew's name goes only on mail he wrote or approved (docs/decisions/agents.md,
# rule 1); camp emails move to ANDREW as he approves their wording (#198).
ANDREW = "Andrew at Bunkcheck"
BUNKCHECK = "Bunkcheck"


def button(label: str, url: str) -> str:
    """The one action that matters in an email."""
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 20px"><tr>'
            f'<td style="border-radius:999px;background:{INK}"><a href="{escape(url)}" '
            f'style="display:inline-block;padding:12px 22px;font:600 16px/1 {FONT};color:#FFFFFF;'
            f'text-decoration:none;border-radius:999px">{escape(label)}</a></td></tr></table>')


def link(label: str, url: str, *, quiet: bool = False) -> str:
    """Any other link: a readable label, never the bare address."""
    return f'<a href="{escape(url)}" style="color:{MUTED if quiet else INK}">{escape(label)}</a>'


def box(inner: str) -> str:
    """A scannable block for facts: a listing, a date, before and after."""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:4px 0 20px">'
            f'<tr><td style="background:{PAPER};border:1px solid {LINE};border-radius:12px;padding:14px 18px;'
            f'font:15px/1.55 {FONT};color:{INK}">{inner}</td></tr></table>')


def possessive(name: str) -> str:
    """"Lakeside Arts'" and "Riverside Soccer's"."""
    return f"{name}'" if name.endswith("s") else f"{name}'s"


def short_url(url: str) -> str:
    """A link label for a camp's own site: the address without the scheme or a trailing slash."""
    return url.split("://", 1)[-1].rstrip("/")


def wrap(body: str, *, preheader: str, why: str, legal: str = "") -> str:
    """The whole email around `body`.

    preheader: the line inboxes show after the subject; the first useful sentence.
    why: plain text, why this email came to this address.
    legal: optional HTML lines under it (the owner emails' postal address and "reply stop").
    """
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light only">
<!-- {MARK} --></head>
<body style="margin:0;padding:0;background:{PAPER}">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{escape(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{PAPER}"><tr><td align="center" style="padding:28px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px">
<tr><td style="padding:0 4px 16px"><table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td><img src="{LOGO}" width="28" height="28" alt="" style="display:block;border-radius:7px"></td>
<td style="padding-left:10px;font:800 18px/1 {FONT};color:{INK};letter-spacing:-0.01em">Bunkcheck</td></tr></table></td></tr>
<tr><td style="background:{CARD};border:1px solid {LINE};border-radius:16px;padding:28px 28px 12px;font:16px/1.6 {FONT};color:{INK}">{body}</td></tr>
<tr><td style="padding:18px 8px 0;font:13px/1.55 {FONT};color:{MUTED}">{escape(why)}{"<br>" + legal if legal else ""}<br>Bunkcheck · Providence, Rhode Island · <a href="https://www.bunkcheck.ai/privacy" style="color:{MUTED}">Privacy</a></td></tr>
</table></td></tr></table></body></html>'''

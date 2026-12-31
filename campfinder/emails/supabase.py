"""The sign-in emails Supabase sends, in the shared layout (issue #199).

Supabase sends these, not our code, from templates pasted into its dashboard. This module
builds them from layout.wrap so they look like every other Bunkcheck email, and writes them to
docs/email/supabase/ for the record:

    python -m campfinder.emails.supabase

The site only calls signInWithOtp (frontend/lib/auth.ts), so two templates are used: Magic Link
for someone who has an account, and Confirm signup for a first sign-in when email confirmation is
on. Nothing calls updateUser, so the change-of-address email is never sent.

{{ .ConfirmationURL }} is Supabase's own variable; it fills in the one-time link.
tests/test_email_layout.py checks the files match what this builds.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path

from campfinder.emails import layout

OUT = Path(__file__).resolve().parents[2] / "docs" / "email" / "supabase"
LINK = "{{ .ConfirmationURL }}"


@dataclass(frozen=True)
class Template:
    file: str       # docs/email/supabase/<file>
    name: str       # the template's name in Supabase
    subject: str
    html: str


def _body(lead: str, button: str, ignore: str) -> str:
    return f"<p style='margin:0'>{escape(lead)}</p>" + layout.button(button, LINK) + layout.note(escape(ignore))


def templates() -> list[Template]:
    why = "You get this because someone asked to sign in to Bunkcheck with this address."
    return [
        Template("magic-link.html", "Magic Link", "Your Bunkcheck sign-in link", layout.wrap(
            _body("This link works once.", "Sign in",
                  "If you didn't ask to sign in, ignore this email. Nobody gets in without this link."),
            heading="Sign in to Bunkcheck", preheader="One tap and you're in. The link works once.", why=why)),
        Template("confirm-signup.html", "Confirm signup", "Confirm your email for Bunkcheck", layout.wrap(
            _body("One tap and you're signed in to Bunkcheck.", "Confirm and sign in",
                  "If you didn't ask for a Bunkcheck account, ignore this email."),
            heading="Confirm your email", preheader="One tap confirms your address and signs you in.", why=why)),
    ]


def write(out: Path = OUT) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for t in templates():
        path = out / t.file
        path.write_text(t.html + "\n")
        paths.append(path)
    return paths


if __name__ == "__main__":
    for p in write():
        print(p)

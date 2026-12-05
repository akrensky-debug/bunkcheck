"""Operator emails that predate owner confirmation: the claim verification link."""

from __future__ import annotations

import html
from urllib.parse import quote

from campfinder.config import get_settings
from campfinder.emails import layout
from campfinder.mailer import Email, get_mailer


def claim_link(token: str) -> str:
    """The claim page with the code already in its box. Opening it claims nothing: the owner still
    presses the button, so a mail scanner that opens links can't complete a claim (issue #196)."""
    return f"{get_settings().frontend_url.rstrip('/')}/operators/claim?step=code&token={quote(token)}"


async def send_claim_verification_email(to_email: str, camp_id: str, camp_name: str, token: str) -> bool:
    """Email the link that proves the operator reads this address. Goes through the shared mailer,
    so nothing is sent unless EMAIL_MODE=resend."""
    page = claim_link(token)
    text = (f"Hi,\n\nYou asked to claim the listing for {camp_name} on Bunkcheck.\n\n"
            f"Confirm it's you: {page}\n\n"
            "If you didn't ask for this, ignore this email; nothing changes.\n\nBunkcheck")
    body = (f"<p>Hi,</p><p>You asked to claim the listing for <strong>{html.escape(camp_name)}</strong> on "
            f"Bunkcheck. Confirm it's you:</p>" + layout.button("Confirm my claim", page)
            + f"<p style='color:{layout.MUTED};font-size:14px'>If you didn't ask for this, ignore this email; "
            "nothing changes.</p><p>Bunkcheck</p>")
    email_html = layout.wrap(body, preheader=f"You asked to claim the listing for {camp_name}. One button finishes it.",
                             why=f"You get this because someone asked to claim {camp_name} on Bunkcheck with this address.")
    return await get_mailer().send(Email(to=to_email, subject=f"Confirm your claim for {camp_name}", html=email_html,
                                         text=text, from_name=layout.BUNKCHECK))

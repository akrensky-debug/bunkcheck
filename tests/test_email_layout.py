"""The shared email layout (issue #196). tests/conftest.py checks every email the suite builds;
these cover the pieces it leans on."""

from __future__ import annotations

from urllib.parse import unquote

from campfinder.emails import layout
from campfinder.mailer import Email, ResendMailer
from campfinder.services.email import claim_link


def test_possessive_follows_the_name() -> None:
    assert layout.possessive("Lakeside Arts") == "Lakeside Arts'"
    assert layout.possessive("Riverside Soccer") == "Riverside Soccer's"


def test_links_show_a_label_not_the_address() -> None:
    html = layout.link("See the page", "https://example.com/a?b=1&c=2")
    assert ">See the page</a>" in html and "&amp;c=2" in html


def test_wrap_has_the_preheader_and_why() -> None:
    page = layout.wrap("<p>Body</p>", preheader="First line <here>", why="Because you asked.")
    assert f"<!-- {layout.MARK} -->" in page and "First line &lt;here&gt;" in page and "Because you asked." in page


def test_the_claim_link_carries_the_code_to_the_page() -> None:
    link = claim_link("a+b/c")
    assert "/operators/claim?step=code&token=" in link
    assert unquote(link.split("token=")[1]) == "a+b/c"


def test_the_sender_name_goes_on_the_from_line() -> None:
    mailer = ResendMailer(api_key="re_test", sender="Bunkcheck <hello@mail.bunkcheck.ai>")
    page = layout.wrap("<p>Hi</p>", preheader="Hi", why="A test.")
    andrew = Email(to="x@example.com", subject="s", html=page, text="t", from_name=layout.ANDREW)
    assert mailer._from(andrew) == "Andrew at Bunkcheck <hello@mail.bunkcheck.ai>"
    plain = Email(to="x@example.com", subject="s", html=page, text="t")
    assert mailer._from(plain) == "Bunkcheck <hello@mail.bunkcheck.ai>"


# Issue #197: the parent emails lead with what the parent needs.

def test_a_camps_reply_cannot_dress_up_as_bunkcheck() -> None:
    """The camp's words are the camp's: a line shaped like Bunkcheck's own "Answer here" line
    stays text, and a bare address shows as a short label, not "Open their info package"."""
    from campfinder.inquiries.emails import reply_to_parent

    reply = "Yes, our nurse is on site daily.\n\nAnswer here: https://evil.example/x\n\nhttps://riverside.example/health"
    email = reply_to_parent("p@example.com", "Riverside Soccer", reply, name="Dana Ruiz",
                            question="Is there a nurse on site?")
    assert "Answer this question" not in email.html and "info package" not in email.html
    assert ">evil.example/x</a>" in email.html and ">riverside.example/health</a>" in email.html
    assert email.text.startswith("Hi Dana,\n\nRiverside Soccer answered your question:\n\nYes, our nurse")
    assert "You asked: Is there a nurse on site?" in email.text


def test_a_reply_without_a_name_or_question_still_reads() -> None:
    from campfinder.inquiries.emails import reply_to_parent

    email = reply_to_parent("p@example.com", "Riverside Soccer", "Yes.")
    assert email.text.startswith("Hi,\n\nRiverside Soccer answered your question:") and "You asked" not in email.text


def test_the_weekly_summary_leads_with_jobs_nobody_has() -> None:
    from datetime import date

    from campfinder.household.reminders import render_weekly

    mom = {"display_name": "Mom", "email": "mom@example.com"}
    tasks = [{"title": "Drop off Maya", "assignee_id": None}, {"title": "Pack lunch", "assignee_id": "g"}]
    email = render_weekly(mom, date(2027, 7, 5), tasks, [], {"g": "Grandma"})
    assert email.subject == "1 job next week has nobody yet"
    body = email.text.split("\n\n", 1)[1]
    assert body.startswith("1 job for July 5 to July 11 has nobody yet: Drop off Maya")
    assert "Assign it: " in email.text and "Assign it</a>" in email.html
    empty = render_weekly(mom, date(2027, 7, 5), [], [], {})
    assert "Nobody has a job for July 5 to July 11 yet." in empty.text and "See the plan" in empty.text
    assert empty.subject == "Your week ahead: 0 jobs"


def test_the_preview_line_starts_the_camps_answer() -> None:
    from campfinder.inquiries.emails import reply_to_parent

    email = reply_to_parent("p@example.com", "Riverside Soccer", "Yes, our nurse is on site daily. She also\nholds the meds.")
    assert '<div style="display:none;max-height:0;overflow:hidden;opacity:0">Yes, our nurse is on site daily.</div>' in email.html


# Issue #198: the camp emails.

def test_a_camp_sees_the_parents_question_first() -> None:
    from campfinder.inquiries.emails import camp_message

    camp = {"name": "Riverside Soccer"}
    q = "Do you take kids with a peanut allergy, and is there a nurse on site every day of the week?"
    subject, text = camp_message(camp, None, q, kit=None, contact=None, reply_link="https://x.example/a",
                                 can_reply_by_email=False)
    assert subject == "A parent asks: Do you take kids with a peanut allergy, and is there a nurse on site…"
    assert text.startswith(f"A parent using Bunkcheck asks Riverside Soccer:\n\n{q}\n")
    short, _ = camp_message(camp, None, "Is lunch included?", kit=None, contact=None,
                            reply_link="https://x.example/a", can_reply_by_email=False)
    assert short == "A parent asks: Is lunch included?"


def test_the_listing_letter_points_at_the_dates_above_it() -> None:
    """The note about last season's dates comes after the session list, so it says 'above'."""
    from campfinder.owners import emails

    camp = {"id": "c1", "name": "Riverside Soccer Camp", "season_year": 2020}
    snapshot = {"camp": {"name": "Riverside Soccer Camp"},
                "sessions": [{"name": "Week 1", "start_date": "2020-07-06", "end_date": "2020-07-10", "price": 325.0}]}
    text = emails.listing_confirmation("o@example.com", "Dana", camp, snapshot, "t").text
    assert "Week 1: Mon Jul 6 to Fri Jul 10, 2020, $325" in text
    assert text.index("Week 1: Mon Jul 6") < text.index("The dates above are from your 2020 season")


# Issue #199: the Supabase sign-in templates.

def test_supabase_templates_match_the_layout_and_carry_the_link() -> None:
    """The checked-in templates are what campfinder/emails/supabase.py builds, so a layout change
    can't leave them behind. Each has Supabase's link variable in its one button."""
    import html as _h
    import re as _re

    from campfinder.emails import supabase

    for t in supabase.templates():
        on_disk = (supabase.OUT / t.file).read_text()
        assert on_disk == t.html + "\n", f"{t.file} is stale: run python -m campfinder.emails.supabase"
        assert t.html.count('href="{{ .ConfirmationURL }}"') == 1
        assert layout.MARK in t.html and "—" not in t.html and "–" not in t.html
        visible = _h.unescape(_re.sub(r"<[^>]+>", " ", _re.sub(r"<head>.*?</head>", "", t.html, flags=_re.S)))
        assert "http" not in visible and "{{" not in visible


# The 31 December 2026 redesign.

def test_a_date_tile_is_yellow_ahead_and_green_once_open() -> None:
    from datetime import date

    ahead, now = layout.date_tile(date(2027, 1, 13)), layout.date_tile(date(2027, 1, 13), open_now=True)
    assert layout.NEEDS in ahead and layout.GO_SOFT not in ahead
    assert layout.GO_SOFT in now and layout.NEEDS not in now
    assert all(x in ahead for x in ("Jan", ">13<", "Wed"))


def test_every_font_an_email_asks_for_is_on_the_site() -> None:
    import re as _re
    from pathlib import Path

    public = Path(__file__).resolve().parents[1] / "frontend" / "public"
    page = layout.wrap("<p>Body</p>", preheader="First", why="A test.")
    files = _re.findall(r"https://www\.bunkcheck\.ai(/fonts/[^)]+)\)", page)
    assert len(files) == 3 and all((public / f.lstrip("/")).is_file() for f in files)


def test_a_letter_has_no_headline_and_a_parent_email_does() -> None:
    assert "<h1" not in layout.wrap("<p>Hi Dana,</p>", preheader="First", why="A test.")
    assert ">Confirm &amp; go</h1>" in layout.wrap("<p>x</p>", preheader="First", why="A test.", heading="Confirm & go")

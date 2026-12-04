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

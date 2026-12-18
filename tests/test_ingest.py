"""The listing tool: turning pages into text, refusing unsafe URLs and bad pages, and the model call."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from campfinder.ingest import extract, fetch
from campfinder.ingest.schema import ProposedListing


SAMPLE_HTML = """
<html><head><title>Riverbend Day Camp</title><style>.x{}</style></head>
<body><script>var a=1;</script>
<h1>Riverbend Day Camp</h1>
<p>Ages 6 to 12. Weekly sessions June 21 to August 13, 2027.</p>
<ul><li>Week 1: June 21-25, $350</li><li>Week 2: June 28-July 2, $350</li></ul>
<a href="/register">Register here</a> <a href="mailto:x@y">Email</a>
</body></html>
"""


def test_html_to_text_strips_scripts_and_keeps_links() -> None:
    text, title, links = fetch.html_to_text(SAMPLE_HTML, "https://riverbend.example/summer")
    assert title == "Riverbend Day Camp"
    assert "var a=1" not in text and ".x{}" not in text
    assert "Week 1: June 21-25, $350" in text
    assert ("Register here", "https://riverbend.example/register") in links


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/admin", "http://localhost:8000/", "http://10.0.0.5/", "http://169.254.169.254/latest/meta-data",
    "ftp://example.com/x", "http://user:pw@example.com/",
])
def test_unsafe_urls_are_refused(url: str) -> None:
    with pytest.raises(fetch.UnsafeURL):
        fetch.check_url(url)


def test_read_local_html(tmp_path: Path) -> None:
    p = tmp_path / "camp.html"
    p.write_text(SAMPLE_HTML)
    source = fetch.read_file(p)
    assert source.kind == "html" and source.title == "Riverbend Day Camp"


def _pdf(pages: list[list[str]]) -> bytes:
    """A small but real PDF: one Helvetica line of text per entry, one page per list."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for lines in pages:
        ops = "".join(f"BT /F1 12 Tf 72 {720 - 20 * i} Td ({line}) Tj ET\n" for i, line in enumerate(lines))
        objects.append(f"<< /Length {len(ops)} >>\nstream\n{ops}endstream")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                       f"/Resources << /Font << /F1 3 0 R >> >> /Contents {len(objects)} 0 R >>")
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offsets = b"%PDF-1.4\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    return out + f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()


def test_read_local_pdf(tmp_path: Path) -> None:
    """The brochure path: pypdf reads each page, and pages are joined by one blank line."""
    p = tmp_path / "brochure.pdf"
    p.write_bytes(_pdf([["Riverbend Day Camp", "Ages 6 to 12."],
                        ["Week 1: June 21 to 25, 2027, $350"]]))
    source = fetch.read_file(p)
    assert source.kind == "pdf"
    assert source.text == "Riverbend Day Camp\nAges 6 to 12.\n\nWeek 1: June 21 to 25, 2027, $350"


def _source(text: str) -> fetch.Source:
    return fetch.Source(url="https://camp.example", kind="html", title=None, text=text)


@pytest.mark.parametrize("text", ["Please wait while your request is being verified...",
                                  "One moment, please... " + "word " * 60])
def test_bot_check_pages_are_refused(text: str) -> None:
    with pytest.raises(fetch.FetchError, match="bot-check"):
        fetch.check_content(_source(text))


def test_near_empty_pages_are_refused() -> None:
    with pytest.raises(fetch.FetchError, match="almost no text"):
        fetch.check_content(_source("Loading"))


def test_real_page_passes_even_if_it_mentions_javascript() -> None:
    text = "Riverbend Day Camp, ages 6 to 12, $250 a week. " * 30 + "Please enable JavaScript and cookies for the map."
    assert fetch.check_content(_source(text)).text == text


async def test_extract_uses_structured_output(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}

    class FakeMessages:
        async def create(self, **kwargs):
            captured.update(kwargs)
            call = SimpleNamespace(type="tool_use", name="record_listing",
                                   input={"name": "Riverbend Day Camp", "city": "Providence", "state": "RI"})
            return SimpleNamespace(stop_reason="tool_use", content=[SimpleNamespace(type="text", text="Done."), call])

    fake_client = SimpleNamespace(messages=FakeMessages())
    source = fetch.Source(url="https://riverbend.example", kind="html", title="Riverbend", text="Ages 6 to 12",
                          links=[("Register", "https://riverbend.example/register")])
    listing = await extract.extract_listing(source, client=fake_client, model="claude-opus-5-5", today=date(2026, 10, 1))
    assert listing.name == "Riverbend Day Camp"
    assert listing.website_url == "https://riverbend.example"
    assert isinstance(listing, ProposedListing)
    assert captured["tools"] == [extract.TOOL] and captured["tool_choice"] == {"type": "auto"}
    assert captured["model"] == "claude-opus-5-5"
    assert captured["system"][-1]["cache_control"] == {"type": "ephemeral"}
    assert "Today is 2026-10-01" in captured["messages"][0]["content"]
    assert "Register: https://riverbend.example/register" in captured["messages"][0]["content"]

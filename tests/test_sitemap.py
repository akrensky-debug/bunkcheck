"""The sitemap's list of camps: every listed camp once, across pages, and none that was taken down."""

from __future__ import annotations

from campfinder.services import pages, sitemap


def _camps(db, n: int) -> None:
    db.table("camps").insert([
        {"id": f"aaaaaaaa-0000-0000-0000-{i:012d}", "name": f"Camp {i}", "slug": f"camp-{i}", "city": "Providence",
         "state": "RI", "is_active": i != 2, "last_updated_date": "2026-12-21T00:00:00+00:00"}
        for i in range(1, n + 1)]).execute()


def test_lists_every_live_camp_once_across_pages(db, monkeypatch) -> None:
    monkeypatch.setattr(pages, "PAGE", 2)
    _camps(db, 7)
    assert [c["ref"] for c in sitemap.camp_addresses()] == [f"camp-{i}" for i in (1, 3, 4, 5, 6, 7)]


def test_endpoint_gives_the_address_and_date_and_falls_back_to_the_id(db, client) -> None:
    _camps(db, 1)
    db.table("camps").insert({"id": "bbbbbbbb-0000-0000-0000-000000000001", "name": "No slug", "slug": None,
                              "city": "Providence", "state": "RI", "is_active": True}).execute()
    res = client.get("/api/v1/sitemap/camps")
    assert res.status_code == 200 and "max-age" in res.headers["cache-control"]
    assert [c["ref"] for c in res.json()] == ["camp-1", "bbbbbbbb-0000-0000-0000-000000000001"]
    assert res.json()[0]["updated"].startswith("2026-12-21") and res.json()[1]["updated"] is None

"""Every listed camp's address, for the site's sitemap.xml (frontend/app/sitemap.ts)."""

from __future__ import annotations

from typing import Any

from campfinder.database import get_supabase

# Supabase answers at most 1,000 rows a request, so this reads in pages, by id.
PAGE = 1000


def camp_addresses() -> list[dict[str, Any]]:
    """The slug (or id) of every camp we list, and when its listing last changed. Camps that were
    taken down are left out, because their pages answer 404."""
    db = get_supabase()
    out: list[dict[str, Any]] = []
    last = "00000000-0000-0000-0000-000000000000"
    while True:
        rows = (db.table("camps").select("id,slug,last_updated_date").eq("is_active", True)
                .gt("id", last).order("id").limit(PAGE).execute().data or [])
        if not rows:
            return out
        out += [{"ref": r.get("slug") or str(r["id"]), "updated": r.get("last_updated_date")} for r in rows]
        last = str(rows[-1]["id"])

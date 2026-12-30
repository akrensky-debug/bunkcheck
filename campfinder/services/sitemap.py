"""Every listed camp's address, for the site's sitemap.xml (frontend/app/sitemap.ts)."""

from __future__ import annotations

from typing import Any

from campfinder.database import get_supabase
from campfinder.services.pages import every_row


def camp_addresses() -> list[dict[str, Any]]:
    """The slug (or id) of every camp we list, and when its listing last changed. Camps that were
    taken down are left out, because their pages answer 404."""
    db = get_supabase()
    rows = every_row(lambda: db.table("camps").select("id,slug,last_updated_date").eq("is_active", True))
    return [{"ref": r.get("slug") or str(r["id"]), "updated": r.get("last_updated_date")} for r in rows]

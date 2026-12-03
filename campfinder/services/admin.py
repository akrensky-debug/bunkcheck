"""The admin overview: what has come in, read-only.

Who is an admin is a property of the sign-in account, kept in Supabase: `app_metadata` holds
`"bunkcheck_admin": true`. Only the service key can write app_metadata, so nobody can grant it
to themselves, and removing it takes effect on the next request. See docs/security.md.

Nothing here reads a family's profile, calendar, conversations or info kit. It never returns a
token or a token hash.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

from campfinder.database import get_supabase

ADMIN_FLAG = "bunkcheck_admin"
WAITLIST_SHOWN, ROWS_SHOWN = 500, 100
USAGE_DAYS, USAGE_ROWS = 7, 5000

# What the page shows of each table. Never a token, a token hash or an id that works as a key.
WAITLIST_COLUMNS = ("email", "state", "town", "kids_ages", "created_at")
SUBMISSION_COLUMNS = ("name", "city", "state", "website_url", "email", "contact_name", "contact_role", "status", "created_at")
CLAIM_COLUMNS = ("camp_id", "email", "name", "role", "status", "route", "created_at", "verified_at")
ALERT_COLUMNS = ("camp_id", "email", "confirmed_at", "unsubscribed_at", "created_at")


def is_admin(user_id: str | None) -> bool:
    if not user_id:
        return False
    try:
        res = get_supabase().auth.admin.get_user_by_id(str(user_id))
        meta = getattr(res.user, "app_metadata", None) if res and res.user else None
    except Exception:
        return False
    return isinstance(meta, dict) and meta.get(ADMIN_FLAG) is True


def _count(table: str, **equals: Any) -> int:
    query = get_supabase().table(table).select("id", count="exact")
    for column, value in equals.items():
        query = query.eq(column, value)
    return query.limit(1).execute().count or 0


def _latest(table: str, columns: tuple[str, ...], limit: int) -> list[dict[str, Any]]:
    """The newest rows, holding the named columns and nothing else. The second filter is on
    purpose: these tables hold tokens, and what leaves must not depend on the query alone."""
    rows = (get_supabase().table(table).select(",".join(columns)).order("created_at", desc=True).limit(limit)
            .execute().data or [])
    return [{c: row.get(c) for c in columns} for row in rows]


def _camp_names(rows: list[dict[str, Any]]) -> dict[str, str]:
    ids = sorted({str(r["camp_id"]) for r in rows if r.get("camp_id")})
    if not ids:
        return {}
    found = get_supabase().table("camps").select("id,name").in_("id", ids).execute().data or []
    return {str(c["id"]): c["name"] for c in found}


def overview(now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    sb = get_supabase()

    waitlist = _latest("hand_raisers", WAITLIST_COLUMNS, WAITLIST_SHOWN)
    submissions = _latest("camp_submissions", SUBMISSION_COLUMNS, ROWS_SHOWN)
    claims = _latest("claim_requests", CLAIM_COLUMNS, ROWS_SHOWN)
    alerts = _latest("registration_alerts", ALERT_COLUMNS, ROWS_SHOWN)

    names = _camp_names(claims + alerts)
    for row in claims + alerts:
        row["camp_name"] = names.get(str(row.pop("camp_id", None) or ""))

    since = (now - timedelta(days=USAGE_DAYS)).isoformat()
    events = sb.table("analytics_events").select("event").gte("created_at", since).limit(USAGE_ROWS).execute().data or []

    waitlist_total = _count("hand_raisers")
    by_state = Counter((r.get("state") or "Not given") for r in waitlist)
    return {
        "generated_at": now.isoformat(),
        "counts": {
            "waitlist": waitlist_total,
            "submissions_pending": _count("camp_submissions", status="pending"),
            "claims_needing_review": _count("claim_requests", status="needs_review"),
            "alerts": _count("registration_alerts"),
            "camps_listed": _count("camps", is_active=True),
        },
        "waitlist": waitlist,
        # From the rows shown. With more people than that on the list, this is the newest of them.
        "waitlist_by_state": dict(by_state.most_common()),
        "waitlist_shown": len(waitlist),
        "submissions": submissions,
        "claims": claims,
        "alerts": alerts,
        "usage": {"days": USAGE_DAYS, "events": dict(Counter(e["event"] for e in events).most_common()),
                  "capped": len(events) >= USAGE_ROWS},
    }

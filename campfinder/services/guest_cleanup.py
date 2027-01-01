"""Remove guest families nobody is using.

Opening the planner, the household page or the assistant creates a guest family, a row anyone
holding its id can use (campfinder/auth.py). Search engines, link previews and people who look once and leave create
them too, so they pile up. Decided by Andrew on 27 November 2026:

    nothing in it                   deleted 24 hours after it was created
    something in it, never saved    deleted after 30 days with no activity

Never touched: a family with an account, a family with household members (its owner's account
was deleted and it stays locked), and a guest family holding an inquiry that reached a camp,
which is a billing record (docs/legal/retention.md, "Inquiries when a family is deleted").

Runs from the hourly tick (campfinder/jobs/tick.py).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from campfinder.database import get_supabase

EMPTY_AFTER = timedelta(hours=24)
IDLE_AFTER = timedelta(days=30)
MAX_PER_RUN = 500     # one tick never deletes more than this; the next tick carries on
MAX_SCANNED = 5000    # nor reads more than this many guest families. Past that, move this to SQL
_PAGE = 100

# Everything a family can make, with the column that says when the row last changed. All of
# these cascade when the family row goes. ai_spend_daily is bookkeeping and is left out: it
# exists only where a conversation does.
CONTENT: dict[str, str] = {
    "agent_conversations": "updated_at",
    "plan_picks": "updated_at",
    "family_events": "created_at",
    "family_tasks": "updated_at",
    "family_registrations": "updated_at",
    "booking_attempts": "updated_at",
    "family_kits": "updated_at",
    "kit_shares": "created_at",
    "plan_shares": "created_at",
    "registration_reminder_prefs": "updated_at",
    "family_audit_log": "created_at",
    "inquiries": "created_at",
}
_REACHED_A_CAMP = ("confirmed", "delivered")


def _when(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        at = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)


def _due(sb: Any, families: list[dict[str, Any]], now: datetime, out: dict[str, int]) -> list[tuple[str, str]]:
    """Which of these guest families are past their limit, and why."""
    ids = [str(f["id"]) for f in families]

    # A family with members was claimed once. It is not a guest, whatever its owner column says.
    claimed = {str(r["family_id"]) for r in
               sb.table("family_members").select("family_id").in_("family_id", ids).execute().data or []}

    last: dict[str, datetime] = {}
    billing: set[str] = set()
    for table, column in CONTENT.items():
        cols = f"family_id,{column}" + (",status" if table == "inquiries" else "")
        for row in sb.table(table).select(cols).in_("family_id", ids).execute().data or []:
            fid = str(row["family_id"])
            at = _when(row.get(column)) or now   # a row with no time counts as active now
            if fid not in last or at > last[fid]:
                last[fid] = at
            if table == "inquiries" and row.get("status") in _REACHED_A_CAMP:
                billing.add(fid)

    due: list[tuple[str, str]] = []
    for family in families:
        fid = str(family["id"])
        if fid in claimed:
            continue
        if fid in billing:
            out["kept_for_billing"] += 1
            continue
        if fid not in last and not family.get("profile"):
            due.append((fid, "empty_deleted"))
            continue
        seen = max(filter(None, [last.get(fid), _when(family.get("updated_at")), _when(family.get("created_at"))]))
        if seen <= now - IDLE_AFTER:
            due.append((fid, "idle_deleted"))
    return due


def _guests(sb: Any, now: datetime) -> Any:
    return (sb.table("families").select("id,profile,created_at,updated_at")
            .is_("owner_user_id", "null").lte("created_at", (now - EMPTY_AFTER).isoformat()))


async def run(now: datetime | None = None, dry_run: bool = False) -> dict[str, int]:
    """Delete the guest families that are past their limit. Returns what it did, by reason."""
    now = now or datetime.now(timezone.utc)
    sb = get_supabase()
    out = {"empty_deleted": 0, "idle_deleted": 0, "kept_for_billing": 0}

    due: list[tuple[str, str]] = []
    cursor: str | None = None
    for _ in range(MAX_SCANNED // _PAGE):
        # Oldest first, a page at a time. Only families old enough to be empty-and-due; an idle
        # one is older still.
        query = _guests(sb, now) if cursor is None else _guests(sb, now).gt("created_at", cursor)
        page = query.order("created_at").limit(_PAGE).execute().data or []
        if not page:
            break
        cursor = str(page[-1]["created_at"])
        if len(page) == _PAGE:
            # The page may have stopped partway through rows that share its last timestamp.
            # Fetch the rest of them, so the next page can start strictly after it.
            have = {str(f["id"]) for f in page}
            same = _guests(sb, now).eq("created_at", cursor).limit(1000).execute().data or []
            page += [f for f in same if str(f["id"]) not in have]
        due.extend(_due(sb, page, now, out))
        if len(due) >= MAX_PER_RUN or len(page) < _PAGE:
            break

    for fid, reason in due[:MAX_PER_RUN]:
        out[reason] += 1
        if not dry_run:
            # The owner check again, in the delete itself: a parent may have signed in since the read.
            sb.table("families").delete().eq("id", fid).is_("owner_user_id", "null").execute()
    return out

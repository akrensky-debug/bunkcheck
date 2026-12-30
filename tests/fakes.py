"""In-memory stand-ins for the Supabase client and the Anthropic streaming API."""

from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

# ---------------------------------------------------------------------------
# Supabase
# ---------------------------------------------------------------------------


def _token() -> str:
    return uuid.uuid4().hex


DEFAULTS: dict[str, dict[str, Any]] = {
    "families": {"profile": {}, "owner_user_id": None, "calendar_token": _token},
    "family_events": {"notes": None, "child_name": None, "camp_id": None, "session_id": None},
    "family_members": {
        "user_id": None, "status": "invited", "kit_access": False, "invite_token_hash": None, "invite_expires_at": None,
        "invited_by": None, "calendar_token": _token, "reminder_pref": "day_before", "weekly_summary": True,
        "accepted_at": None,
    },
    "family_tasks": {
        "notes": None, "child_name": None, "due_time": None, "assignee_id": None, "status": "open", "event_id": None,
        "camp_id": None, "checklist": [], "created_by": None, "completed_by": None, "completed_at": None,
    },
    "plan_picks": {"session_id": None, "state": "idea", "note": None, "added_by": None},
    "plan_shares": {"show_names": False, "revoked_at": None, "open_count": 0, "last_opened_at": None},
    "family_audit_log": {"via": "app", "target_type": None, "target_id": None, "detail": {}},
    "agent_conversations": {"messages": []},
    "reminder_sends": {"task_count": 0},
    "family_registrations": {
        "session_id": None, "child_name": None, "status": "watching", "payment_status": "unpaid", "amount_paid": None,
        "paid_on": None, "balance_due": None, "payment_due_date": None, "forms_due_date": None, "opens_at": None,
        "confirmation_number": None, "notes": None, "remind": True, "event_ids": {}, "registered_at": None,
    },
    "listing_confirmations": {"kind": "listing", "season_year": None, "answer": None, "responded_at": None},
    "registration_windows": {"session_id": None, "closes_at": None, "source_url": None, "verified": False, "notes": None},
    "registration_alerts": {"session_id": None, "confirm_sent_at": None, "confirmed_at": None, "unsubscribed_at": None},
    "heart_keys": {"last_used_at": None, "revoked_at": None},
    "registration_watch_pages": {"last_checked_at": None, "last_status": None, "content_hash": None, "last_error": None},
    "registration_findings": {"opens_time": None, "opens_for": None, "note": None, "status": "new",
                              "review_token_hash": None, "handled_by": None, "handled_at": None,
                              "found_at": lambda: datetime.now(timezone.utc).isoformat()},
    "email_suppressions": {"note": None, "created_at": lambda: datetime.now(timezone.utc).isoformat()},
    "owner_messages": {"message_id": None, "sender_verified": False, "subject": None, "camp_id": None,
                       "status": "received", "reason": None, "proposal": None, "applied": None, "handled_by": None,
                       "received_at": lambda: datetime.now(timezone.utc).isoformat(), "handled_at": None,
                       "review_token_hash": None, "review_expires_at": None},
    "inquiries": {"session_id": None, "api_client_id": None, "family_id": None, "family_key": None,
                  "kit_share_id": None, "kit_token": None, "contact": None, "status": "pending",
                  "confirmed_via": None, "confirmed_by_client_id": None,
                  "confirmed_by_client_name": None, "reply_token_hash": None, "camp_contact_id": None, "confirmed_at": None,
                  "delivered_at": None, "delivery_attempts": 0, "billable": False, "bill_reason": None,
                  "price_cents": None, "replies": [], "last_reply_at": None, "redacted_at": None},
    "camp_inquiry_settings": {"billing_opted_in": False, "monthly_cap": None, "opted_in_at": None, "changed_by": None},
    "claim_requests": {"name": None, "role": None, "status": "pending", "verification_token": None, "route": None,
                       "token_hash": None, "token_sent_at": None, "verified_at": None},
    "camp_ownership": {"contact_name": None, "role": None, "verified": False, "plan": "free"},
    "ai_spend_daily": {"family_id": None, "cost_micros": 0, "calls": 0},
    "hand_raisers": {"state": None, "town": None, "kids_ages": []},
    "parent_reporters": {"confirm_token_hash": None, "confirm_sent_at": None, "confirmed_at": None, "stop_token": None},
    "parent_checks": {"session_id": None, "value_seen": None, "says": None, "basis": None, "evidence_url": None,
                      "reporter_id": None, "confirmed_at": None, "reason": None, "handled_by": None,
                      "handled_at": None, "listing_change_id": None, "told_at": None, "told_status": None},
    "listing_changes": {"session_id": None, "actor": None, "old_value": None, "new_value": None,
                        "raw_message": None},
    "booking_attempts": {"registration_id": None, "consent": None, "provider_ref": None, "error": None,
                         "status": "quoted", "environment": "sandbox"},
}
UNIQUE = {
    "registration_reminder_sends": [("registration_id", "kind", "due_on", "days_before")],
    "registration_alerts": [("camp_id", "session_id", "email"), ("token",)],
    "registration_alert_sends": [("alert_id", "kind", "opens_at")],
    "heart_keys": [("key_hash",)],
    "hand_raisers": [("email",)],
    "parent_reporters": [("email",)],
    "family_members": [("family_id", "email")],
    "plan_picks": [("family_id", "child_name", "week_of", "camp_id")],
    "reminder_sends": [("member_id", "kind", "period")],
}
# family_id is ON DELETE SET NULL here, not CASCADE (migration 0048).
SET_NULL_ON_FAMILY_DELETE = {"inquiries"}
SERIAL = {"csp_reports", "family_audit_log", "reminder_sends", "kit_share_events", "activity_demand", "registration_reminder_sends",
          "registration_alert_sends", "result_appearances"}


MAX_ROWS = 1000


class Result:
    def __init__(self, data: list[dict[str, Any]], count: int | None = None):
        self.data, self.count = data, count


class Query:
    def __init__(self, db: "FakeSupabase", table: str):
        self.db, self.table = db, table
        self.filters: list[tuple[str, str, Any]] = []
        self.op = "select"
        self.payload: Any = None
        self._order: tuple[str, bool] | None = None
        self._limit: int | None = None
        self._count: str | None = None
        self.on_conflict: list[str] = []

    # builders
    def select(self, *_a: Any, count: str | None = None, **_k: Any) -> "Query":
        self.op, self._count = "select", count
        return self

    def insert(self, rows: Any, **_k: Any) -> "Query":
        self.op, self.payload = "insert", rows
        return self

    def upsert(self, rows: Any, on_conflict: str = "", **_k: Any) -> "Query":
        self.op, self.payload = "upsert", rows
        self.on_conflict = [c.strip() for c in on_conflict.split(",") if c.strip()]
        return self

    def update(self, values: dict[str, Any]) -> "Query":
        self.op, self.payload = "update", values
        return self

    def delete(self) -> "Query":
        self.op = "delete"
        return self

    def eq(self, col: str, v: Any) -> "Query":
        self.filters.append(("eq", col, v))
        return self

    def neq(self, col: str, v: Any) -> "Query":
        self.filters.append(("neq", col, v))
        return self

    def in_(self, col: str, vs: list[Any]) -> "Query":
        self.filters.append(("in", col, [str(v) for v in vs]))
        return self

    def contains(self, col: str, vs: list[Any]) -> "Query":
        self.filters.append(("contains", col, [str(v) for v in vs]))
        return self

    def is_(self, col: str, v: Any) -> "Query":
        """PostgREST's `is`: only null is used by the app."""
        assert v in ("null", None), f"the fake only knows is null, not is {v!r}"
        self.filters.append(("is_null", col, None))
        return self

    def gt(self, col: str, v: Any) -> "Query":
        self.filters.append(("gt", col, v))
        return self

    def gte(self, col: str, v: Any) -> "Query":
        self.filters.append(("gte", col, v))
        return self

    def lte(self, col: str, v: Any) -> "Query":
        self.filters.append(("lte", col, v))
        return self

    def order(self, col: str, desc: bool = False) -> "Query":
        self._order = (col, desc)
        return self

    def limit(self, n: int) -> "Query":
        self._limit = n
        return self

    def _match(self, row: dict[str, Any]) -> bool:
        for op, col, v in self.filters:
            have = row.get(col)
            if op == "eq" and (have is None or str(have) != str(v)):
                return False
            if op == "neq" and str(have) == str(v):
                return False
            if op == "is_null" and have is not None:
                return False
            if op == "in" and str(have) not in v:
                return False
            if op == "contains" and not set(v) <= {str(x) for x in have or []}:
                return False
            if op == "gt" and (have is None or str(have) <= str(v)):
                return False
            if op == "gte" and (have is None or str(have) < str(v)):
                return False
            if op == "lte" and (have is None or str(have) > str(v)):
                return False
        return True

    def execute(self) -> Result:
        rows = self.db.tables.setdefault(self.table, [])
        if self.op in ("insert", "upsert"):
            items = self.payload if isinstance(self.payload, list) else [self.payload]
            out = []
            for item in items:
                if self.op == "upsert" and self.on_conflict:
                    existing = next((r for r in rows if all(str(r.get(k)) == str(item.get(k)) for k in self.on_conflict)), None)
                    if existing is not None:
                        existing.update(copy.deepcopy(item))
                        out.append(copy.deepcopy(existing))
                        continue
                row = {}
                for k, v in DEFAULTS.get(self.table, {}).items():
                    row[k] = v() if callable(v) else copy.deepcopy(v)
                row.update(copy.deepcopy(item))
                if self.table in SERIAL:
                    row.setdefault("id", len(rows) + 1)
                else:
                    row.setdefault("id", str(uuid.uuid4()))
                row.setdefault("created_at", datetime.now(timezone.utc).isoformat())
                for cols in UNIQUE.get(self.table, []):
                    key = tuple(str(row.get(c)).lower() for c in cols)
                    if any(tuple(str(r.get(c)).lower() for c in cols) == key for r in rows):
                        raise Exception(f"duplicate key value violates unique constraint on {self.table}{cols}")
                rows.append(row)
                out.append(copy.deepcopy(row))
            return Result(out)
        matched = [r for r in rows if self._match(r)]
        if self.op == "update":
            for r in matched:
                r.update(copy.deepcopy(self.payload))
            return Result(copy.deepcopy(matched))
        if self.op == "delete":
            for r in matched:
                rows.remove(r)
                self.db.cascade(self.table, r)
            return Result(copy.deepcopy(matched))
        if self._order:
            col, desc = self._order
            matched = sorted(matched, key=lambda r: str(r.get(col) or ""), reverse=desc)
        total = len(matched)   # count="exact" counts every match, whatever the limit
        # Supabase answers at most 1,000 rows a request, and doesn't say so when it leaves some out.
        matched = matched[: MAX_ROWS if self._limit is None else min(self._limit, MAX_ROWS)]
        return Result(copy.deepcopy(matched), total if self._count else None)


@dataclass
class FakeAuth:
    tokens: dict[str, str] = field(default_factory=dict)   # access token -> user id
    emails: dict[str, str] = field(default_factory=dict)   # user id -> email
    admins: set[str] = field(default_factory=set)          # user ids with app_metadata.bunkcheck_admin

    def get_user(self, token: str) -> Any:
        uid = self.tokens.get(token)
        return SimpleNamespace(user=SimpleNamespace(id=uid, email=self.emails.get(uid))) if uid else None

    deleted: list[str] = field(default_factory=list)       # user ids removed with admin.delete_user
    db: Any = None

    @property
    def admin(self) -> Any:
        return SimpleNamespace(get_user_by_id=lambda uid: SimpleNamespace(
            user=SimpleNamespace(id=uid, email=self.emails.get(str(uid)),
                                 app_metadata={"provider": "email", **({"bunkcheck_admin": True} if str(uid) in self.admins else {})})),
            delete_user=self._delete_user)

    def _delete_user(self, uid: str) -> None:
        """Like Supabase: the account goes, its member rows cascade, an owned family loses its owner."""
        uid = str(uid)
        if uid not in self.emails:
            raise Exception("User not found")
        self.emails.pop(uid)
        self.tokens = {t: u for t, u in self.tokens.items() if u != uid}
        self.deleted.append(uid)
        if self.db is not None:
            for m in [m for m in self.db.tables.get("family_members", []) if str(m.get("user_id")) == uid]:
                self.db.table("family_members").delete().eq("id", m["id"]).execute()
            for f in self.db.tables.get("families", []):
                if str(f.get("owner_user_id")) == uid:
                    f["owner_user_id"] = None


class FakeSupabase:
    def __init__(self) -> None:
        self.tables: dict[str, list[dict[str, Any]]] = {}
        self.auth = FakeAuth(db=self)

    def table(self, name: str) -> Query:
        return Query(self, name)

    def rpc(self, name: str, params: dict[str, Any]) -> Any:
        """The Postgres functions the backend calls, with the same results (migrations/)."""
        result = getattr(self, f"_rpc_{name}")(**params)
        return SimpleNamespace(execute=lambda: Result(result))

    def _spend_row(self, day: str, family_id: str | None) -> dict[str, Any] | None:
        rows = self.tables.setdefault("ai_spend_daily", [])
        return next((r for r in rows if r["day"] == day and r.get("family_id") == family_id), None)

    def _rpc_ai_spend_today(self, p_day: str, p_family_id: str | None) -> list[dict[str, Any]]:
        fam, total = self._spend_row(p_day, p_family_id), self._spend_row(p_day, None)
        return [{"family_micros": fam["cost_micros"] if fam and p_family_id else 0,
                 "total_micros": total["cost_micros"] if total else 0}]

    def _rpc_record_ai_spend(self, p_day: str, p_family_id: str | None, p_cost_micros: int) -> list[dict[str, Any]]:
        families = {str(f["id"]) for f in self.tables.get("families", [])}
        out = {}
        for key, fid in (("total_micros", None), ("family_micros", p_family_id)):
            if fid is not None and str(fid) not in families:
                out[key] = 0
                continue
            row = self._spend_row(p_day, fid)
            if row is None:
                self.table("ai_spend_daily").insert({"day": p_day, "family_id": fid}).execute()
                row = self._spend_row(p_day, fid)
            row["cost_micros"] += p_cost_micros
            row["calls"] += 1
            out[key] = row["cost_micros"]
        return [out]

    def cascade(self, table: str, row: dict[str, Any]) -> None:
        if table == "families":
            for t, rows in self.tables.items():
                if t in SET_NULL_ON_FAMILY_DELETE:
                    for r in rows:
                        if str(r.get("family_id")) == str(row["id"]):
                            r["family_id"] = None
                    continue
                self.tables[t] = [r for r in rows if str(r.get("family_id")) != str(row["id"])]
        if table == "family_members":
            for t in self.tables.get("family_tasks", []):
                for col in ("assignee_id", "created_by", "completed_by"):
                    if str(t.get(col)) == str(row["id"]):
                        t[col] = None
            self.tables["reminder_sends"] = [r for r in self.tables.get("reminder_sends", [])
                                             if str(r["member_id"]) != str(row["id"])]
            self.tables["agent_conversations"] = [r for r in self.tables.get("agent_conversations", [])
                                                  if str(r.get("started_by")) != str(row["id"])]
        if table == "registration_alerts":
            self.tables["registration_alert_sends"] = [r for r in self.tables.get("registration_alert_sends", [])
                                                       if str(r["alert_id"]) != str(row["id"])]
        if table == "family_events":
            for t in self.tables.get("family_tasks", []):
                if str(t.get("event_id")) == str(row["id"]):
                    t["event_id"] = None

    def add_user(self, user_id: str, email: str, token: str) -> None:
        self.auth.tokens[token] = user_id
        self.auth.emails[user_id] = email


# ---------------------------------------------------------------------------
# Anthropic
# ---------------------------------------------------------------------------


@dataclass
class Block:
    type: str
    text: str | None = None
    id: str | None = None
    name: str | None = None
    input: dict[str, Any] | None = None

    def model_dump(self, **_k: Any) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


class FakeStream:
    def __init__(self, response: Any):
        self.response = response

    async def __aenter__(self) -> "FakeStream":
        return self

    async def __aexit__(self, *a: Any) -> None:
        return None

    def __aiter__(self) -> Any:
        async def gen() -> Any:
            for b in self.response.content:
                if b.type == "text":
                    yield SimpleNamespace(type="text", text=b.text)
                elif b.type == "tool_use":
                    yield SimpleNamespace(type="content_block_start", content_block=b)
        return gen()

    async def get_final_message(self) -> Any:
        return self.response


def text_block(text: str) -> Block:
    return Block("text", text=text)


def tool_use_block(name: str, inp: dict[str, Any]) -> Block:
    return Block("tool_use", id=f"toolu_{uuid.uuid4().hex[:8]}", name=name, input=inp)


def usage(input_tokens: int = 1000, output_tokens: int = 500, cache_write: int = 0, cache_read: int = 0) -> Any:
    return SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens,
                           cache_creation_input_tokens=cache_write, cache_read_input_tokens=cache_read)


class FakeAnthropic:
    """Replays scripted turns. A turn is a list of Blocks (tool_use turns stop with
    'tool_use') or a (blocks, stop_reason) pair. Every request is recorded in `calls`
    (also available as `requests`). Each response reports `usage` (default: 1,000 tokens in,
    500 out, about $0.014 on Opus 5.5) and the model that served it."""

    def __init__(self, turns: list[Any], usage: Any = None, model: str = "claude-opus-5-5"):
        self.usage = usage if usage is not None else globals()["usage"]()
        self.model = model
        self.turns = list(turns)
        self.calls: list[dict[str, Any]] = []
        self.requests = self.calls
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream))

    def _stream(self, **kwargs: Any) -> FakeStream:
        self.calls.append(copy.deepcopy(kwargs))
        turn = self.turns.pop(0)
        if isinstance(turn, tuple):
            content, stop = turn
        else:
            content = turn
            stop = "tool_use" if any(b.type == "tool_use" for b in content) else "end_turn"
        return FakeStream(SimpleNamespace(content=content, stop_reason=stop, usage=self.usage, model=self.model))

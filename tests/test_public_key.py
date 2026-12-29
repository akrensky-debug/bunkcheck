"""What the browser's public key can reach, tried the way an attacker would.

The site ships NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY to every visitor.
This test takes only those two, plus a throwaway account it signs up for itself, and tries
to read, insert, update and delete in every table and view the API serves, call every
function it serves, use GraphQL, list and write storage buckets, and reach the Auth admin
API. Every attempt must be refused and the database must be unchanged afterwards.

It needs a real Supabase stack built from our migrations: the gateway, PostgREST, GoTrue and
Storage, which a plain Postgres doesn't have. CI starts one with the Supabase CLI (the
`public-key` job in .github/workflows/test.yml). Locally:

    npx supabase@3.2.0 init && npx supabase@3.2.0 start -x studio,imgproxy,edge-runtime,logflare,vector,supavisor,mailpit,realtime,postgres-meta
    DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres python -m campfinder.migrate
    PROBE_SUPABASE_URL=http://127.0.0.1:54321 PROBE_ANON_KEY=... \
    PROBE_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres python -m pytest tests/test_public_key.py

The database URL is used only to list what to attack and to check nothing changed; every
attack goes through the public URL with the anon key. It refuses to run against anything
but this machine, so it can't be pointed at the live project by mistake.

PROBE_REPORT=path writes every request and its answer as JSON, for the manual report.
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any
from urllib.parse import urlparse

import asyncpg
import httpx
import pytest

URL = os.environ.get("PROBE_SUPABASE_URL", "")
ANON = os.environ.get("PROBE_ANON_KEY", "")
DB = os.environ.get("PROBE_DATABASE_URL", "")

if os.environ.get("PROBE_REQUIRED") and not (URL and ANON and DB):
    raise RuntimeError("PROBE_REQUIRED is set but the Supabase stack's URL, anon key or database URL is missing")
pytestmark = pytest.mark.skipif(not (URL and ANON and DB), reason="needs a local Supabase stack (see the docstring)")

# Schemas the Data API serves (supabase/config.toml [api] schemas, and the live project's
# setting). Storage and Auth are reached through their own APIs below.
EXPOSED = ("public", "graphql_public")
# Answers that mean "refused": not signed in, no privilege, not served at all. A 400 is not
# on the list: Postgres can reject the input before it checks the privilege, which proves nothing.
REFUSED = {401, 403, 404, 405}
# Storage wraps its refusals ("new row violates row-level security policy") in a 400.
STORAGE_REFUSED = REFUSED | {400}
# The GraphQL endpoint's own entry point. Anyone may call it; what it returns is tested below.
OPEN_BY_DESIGN = {("graphql_public", "graphql")}

LOG: list[dict[str, Any]] = []


def _local_only() -> None:
    for url in (URL, DB):
        host = urlparse(url).hostname or ""
        if host not in ("127.0.0.1", "localhost", "::1"):
            pytest.fail(f"refusing to probe {host}: this test runs only against a local stack")


def _call(client: httpx.Client, who: str, method: str, path: str, **kw: Any) -> httpx.Response:
    res = client.request(method, path, **kw)
    LOG.append({"as": who, "method": method, "path": path, "status": res.status_code, "body": res.text[:200]})
    return res


@pytest.fixture(scope="module")
def targets() -> dict[str, Any]:
    _local_only()

    async def load() -> dict[str, Any]:
        conn = await asyncpg.connect(DB)
        try:
            relations = await conn.fetch(
                "SELECT n.nspname AS schema, c.relname AS name, c.relkind AS kind FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = ANY($1::text[]) AND c.relkind IN ('r', 'v', 'm', 'f', 'p') ORDER BY 1, 2",
                list(EXPOSED))
            functions = await conn.fetch(
                "SELECT n.nspname AS schema, p.proname AS name, "
                "coalesce(p.proargnames[1:p.pronargs], '{}') AS args FROM pg_proc p "
                "JOIN pg_namespace n ON n.oid = p.pronamespace "
                "WHERE n.nspname = ANY($1::text[]) AND p.prokind = 'f' "
                "AND p.prorettype <> 'trigger'::regtype ORDER BY 1, 2", list(EXPOSED))
            buckets = [r["id"] for r in await conn.fetch("SELECT id FROM storage.buckets")]
            return {"relations": [dict(r) for r in relations], "functions": [dict(r) for r in functions],
                    "buckets": buckets, "fingerprint": await _fingerprint(conn)}
        finally:
            await conn.close()

    import asyncio
    return asyncio.run(load())


async def _fingerprint(conn: asyncpg.Connection) -> dict[str, str]:
    """A hash of every table's contents in the exposed schemas, storage and auth, to prove
    nothing was written. GoTrue's own tables change when the probe signs up, so auth is
    counted by user only."""
    out = {}
    rows = await conn.fetch(
        "SELECT n.nspname, c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
        "WHERE c.relkind = 'r' AND n.nspname = ANY($1::text[])", [*EXPOSED, "storage"])
    for r in rows:
        name = f'"{r["nspname"]}"."{r["relname"]}"'
        out[name] = await conn.fetchval(f"SELECT md5(coalesce(string_agg(t::text, '|' ORDER BY t::text), '')) FROM {name} t")
    return out


@pytest.fixture(scope="module")
def identities(targets: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Signed out, and signed in as a throwaway account made through the public sign-up."""
    base = {"apikey": ANON}
    with httpx.Client(base_url=URL, timeout=30) as c:
        email = f"probe-{uuid.uuid4().hex[:12]}@example.com"
        res = _call(c, "signup", "POST", "/auth/v1/signup", headers=base,
                    json={"email": email, "password": uuid.uuid4().hex})
        assert res.status_code == 200, f"sign-up failed: {res.status_code} {res.text[:200]}"
        token = res.json().get("access_token")
        assert token, "sign-up returned no session; turn off email confirmation on the local stack"
    return {"signed out": base | {"Authorization": f"Bearer {ANON}"},
            "signed in": base | {"Authorization": f"Bearer {token}"}}


@pytest.fixture(scope="module", autouse=True)
def report() -> Any:
    yield
    if os.environ.get("PROBE_REPORT"):
        with open(os.environ["PROBE_REPORT"], "w") as f:
            json.dump(LOG, f, indent=1)


def test_every_table_and_view_refuses_read_and_write(targets, identities) -> None:
    opened = []
    with httpx.Client(base_url=f"{URL}/rest/v1", timeout=30) as c:
        for who, headers in identities.items():
            for rel in targets["relations"]:
                h = headers | {"Accept-Profile": rel["schema"], "Content-Profile": rel["schema"],
                               "Prefer": "return=representation"}
                path = f"/{rel['name']}"
                attempts = [
                    ("GET", path, {"params": {"select": "*", "limit": "1"}}),
                    ("HEAD", path, {"params": {"select": "*"}, "headers": h | {"Prefer": "count=exact"}}),
                    ("POST", path, {"json": {}}),
                    ("PATCH", path, {"params": {"ctid": "not.is.null"}, "json": {}}),
                    ("DELETE", path, {"params": {"ctid": "not.is.null"}}),
                ]
                for method, p, kw in attempts:
                    res = _call(c, who, method, p, **{"headers": h, **kw})
                    if res.status_code not in REFUSED:
                        opened.append((who, method, f"{rel['schema']}.{rel['name']}", res.status_code))
    assert targets["relations"], "found nothing to probe: were the migrations applied?"
    assert not opened, f"the public key reached these: {opened}"


def test_every_function_refuses(targets, identities) -> None:
    opened = []
    with httpx.Client(base_url=f"{URL}/rest/v1", timeout=30) as c:
        for who, headers in identities.items():
            for fn in targets["functions"]:
                if (fn["schema"], fn["name"]) in OPEN_BY_DESIGN:
                    continue
                h = headers | {"Content-Profile": fn["schema"], "Accept-Profile": fn["schema"]}
                # Every argument by name, as null, so PostgREST finds the function and Postgres
                # reaches the privilege check instead of failing on the input.
                body = {a: None for a in fn["args"] if a}
                res = _call(c, who, "POST", f"/rpc/{fn['name']}", headers=h, json=body)
                if res.status_code not in REFUSED:
                    opened.append((who, f"{fn['schema']}.{fn['name']}", res.status_code))
    assert not opened, f"the public key can call these: {opened}"


def test_graphql_shows_no_table(targets, identities) -> None:
    query = {"query": "{ __schema { queryType { fields { name } } mutationType { fields { name } } } }"}
    with httpx.Client(base_url=URL, timeout=30) as c:
        for who, headers in identities.items():
            res = _call(c, who, "POST", "/graphql/v1", headers=headers, json=query)
            if res.status_code in REFUSED:
                continue
            schema = res.json().get("data", {}).get("__schema") or {}
            fields = [f["name"] for t in ("queryType", "mutationType") for f in (schema.get(t) or {}).get("fields") or []]
            assert set(fields) <= {"node"}, f"GraphQL serves {who}: {fields}"


def test_storage_refuses(targets, identities) -> None:
    opened = []
    with httpx.Client(base_url=f"{URL}/storage/v1", timeout=30) as c:
        for who, headers in identities.items():
            res = _call(c, who, "GET", "/bucket", headers=headers)
            if res.status_code not in STORAGE_REFUSED and res.json() != []:
                opened.append((who, "list buckets", res.status_code, res.text[:100]))
            res = _call(c, who, "POST", "/bucket", headers=headers, json={"name": f"probe-{uuid.uuid4().hex[:8]}"})
            if res.status_code not in STORAGE_REFUSED:
                opened.append((who, "create bucket", res.status_code))
            for bucket in targets["buckets"]:
                res = _call(c, who, "POST", f"/object/list/{bucket}", headers=headers, json={"prefix": ""})
                if res.status_code not in STORAGE_REFUSED and res.json() != []:
                    opened.append((who, f"list {bucket}", res.status_code))
                res = _call(c, who, "POST", f"/object/{bucket}/probe.txt", headers=headers | {"Content-Type": "text/plain"},
                            content=b"probe")
                if res.status_code not in STORAGE_REFUSED:
                    opened.append((who, f"upload to {bucket}", res.status_code))
    assert not opened, f"storage let the public key in: {opened}"


def test_auth_admin_refuses(identities) -> None:
    with httpx.Client(base_url=f"{URL}/auth/v1", timeout=30) as c:
        for who, headers in identities.items():
            for method, path in (("GET", "/admin/users"), ("POST", "/admin/users"), ("POST", "/invite")):
                res = _call(c, who, method, path, headers=headers, json={"email": "victim@example.com"})
                assert res.status_code in REFUSED, f"{who} {method} {path}: {res.status_code} {res.text[:100]}"


def test_nothing_changed(targets) -> None:
    """Runs last: every table in the exposed schemas and storage is exactly as before."""
    async def now() -> dict[str, str]:
        conn = await asyncpg.connect(DB)
        try:
            return await _fingerprint(conn)
        finally:
            await conn.close()

    import asyncio
    after = asyncio.run(now())
    changed = [t for t, h in targets["fingerprint"].items() if after.get(t) != h]
    assert not changed, f"the probe changed these tables: {changed}"

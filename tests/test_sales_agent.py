"""The sales agent reads a fixed list of queries and nothing else (docs/decisions/agents.md, rule 3)."""

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent / ".claude" / "agents"
GUARD = ROOT / "sales" / "guard.py"
spec = importlib.util.spec_from_file_location("sales_guard", GUARD)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


def run(payload: str) -> int:
    return subprocess.run([sys.executable, str(GUARD)], input=payload, text=True, capture_output=True).returncode


def call(query: str, project: str = guard.PROJECT) -> str:
    return json.dumps({"tool_name": "mcp__Supabase__execute_sql",
                       "tool_input": {"project_id": project, "query": query}})


def test_every_listed_query_is_allowed():
    queries = guard.allowed_queries()
    assert len(queries) == (ROOT / "sales" / "queries.sql").read_text().count("-- name:")
    for q in queries:
        assert run(call(q + ";")) == 0


@pytest.mark.parametrize("query", [
    "SELECT * FROM families", "UPDATE camps SET is_active = false", "", "DROP TABLE camps",
])
def test_anything_else_is_blocked(query):
    assert run(call(query)) == 2


def test_a_listed_query_with_more_added_is_blocked():
    q = sorted(guard.allowed_queries())[0]
    assert run(call(q + "; DELETE FROM camps")) == 2
    assert run(call(q + " -- x\n; DELETE FROM camps")) == 2


def test_other_projects_and_broken_input_are_blocked():
    assert run(call(sorted(guard.allowed_queries())[0], project="other")) == 2
    assert run("not json") == 2
    assert run("[]") == 2


def test_queries_only_read_and_never_touch_family_tables():
    for q in guard.allowed_queries():
        assert q.upper().startswith("SELECT ")
        assert ";" not in q
        assert not re.search(r"\b(insert|update|delete|drop|alter|truncate|grant|create)\b", q, re.I)
        assert not re.search(r"\b(famil(y|ies)\w*|children|kit_\w+|plan_\w+|hand_raisers|parent_\w+|agent_conversations)\b", q, re.I)


def test_the_agent_has_no_tool_that_writes_or_sends():
    front = (ROOT / "sales.md").read_text().split("---")[1]
    tools = {t.strip() for t in re.search(r"^tools: (.+)$", front, re.M).group(1).split(",")}
    assert tools == {"Read", "Grep", "Glob", "Skill", "mcp__Supabase__execute_sql"}
    assert "sales/guard.py" in front

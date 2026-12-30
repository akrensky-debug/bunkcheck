"""The sales agent has no tool that writes, sends or reaches the database (docs/decisions/agents.md,
rule 3), and the queries behind its brief only read, and never a family table."""

import re
from pathlib import Path

ROOT = Path(__file__).parent.parent / ".claude" / "agents"


def queries() -> list[str]:
    text = re.sub(r"^--.*$", "", (ROOT / "sales" / "queries.sql").read_text(), flags=re.M)
    return [q.strip() for q in re.split(r";\s*$", text, flags=re.M) if q.strip()]


def test_the_agent_only_has_reading_tools():
    front = (ROOT / "sales.md").read_text().split("---")[1]
    tools = {t.strip() for t in re.search(r"^tools: (.+)$", front, re.M).group(1).split(",")}
    assert tools == {"Read", "Grep", "Glob", "Skill"}


def test_queries_only_read_and_never_touch_family_tables():
    found = queries()
    assert len(found) == (ROOT / "sales" / "queries.sql").read_text().count("-- name:")
    for q in found:
        assert q.upper().startswith("SELECT ") and ";" not in q
        assert not re.search(r"\b(insert|update|delete|drop|alter|truncate|grant|create)\b", q, re.I)
        assert not re.search(r"\b(famil(y|ies)\w*|children|kit_\w+|plan_\w+|hand_raisers|parent_\w+|agent_conversations)\b", q, re.I)

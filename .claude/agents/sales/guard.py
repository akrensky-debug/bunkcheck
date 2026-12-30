"""
PreToolUse hook for the sales agent: lets a database call through only if it is one of the
queries in queries.sql, word for word, on the live project. "Permissions are set by role, in
code. A rule in a prompt is not a permission" (docs/decisions/agents.md, rule 3).

Exit 0 allows the call; exit 2 blocks it and tells the agent why. Anything unexpected blocks.
"""

import json
import re
import sys
from pathlib import Path

PROJECT = "cdzzmyambonhkhsoltfw"


def _plain(sql: str) -> str:
    return " ".join(sql.split()).rstrip("; ")


def allowed_queries() -> set[str]:
    text = (Path(__file__).parent / "queries.sql").read_text()
    text = re.sub(r"^--.*$", "", text, flags=re.M)
    return {_plain(q) for q in re.split(r";\s*$", text, flags=re.M) if q.strip()}


def refusal(call: dict) -> str | None:
    """Why this call may not run, or None if it may."""
    args = call.get("tool_input") or {}
    if args.get("project_id") != PROJECT:
        return f"The sales agent only reads project {PROJECT}."
    if _plain(str(args.get("query") or "")) not in allowed_queries():
        return "Not in .claude/agents/sales/queries.sql. Run one of those queries exactly as written."
    return None


def main() -> int:
    try:
        why = refusal(json.load(sys.stdin))
    except Exception as e:  # a guard that can't read the call must not wave it through
        why = f"The guard couldn't check this call: {type(e).__name__}"
    if why:
        print(why, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Reading a whole table through Supabase's REST API.

Supabase answers at most 1,000 rows a request and says nothing when it leaves some out. Any read
that can match more than that goes through here.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

PAGE = 1000
# Ids per request, so the address stays short enough for the proxies in between.
IDS = 100
_FIRST = "00000000-0000-0000-0000-000000000000"


def every_row(query: Callable[[], Any]) -> Iterator[dict[str, Any]]:
    """Each row a query matches, a page at a time, by id. `query` builds the query afresh for
    each page and must select `id`."""
    last = _FIRST
    while True:
        rows = query().gt("id", last).order("id").limit(PAGE).execute().data or []
        yield from rows
        if len(rows) < PAGE:
            return
        last = str(rows[-1]["id"])


def rows_for(client: Any, table: str, column: str, ids: list[str], columns: str = "*") -> list[dict[str, Any]]:
    """Every row of `table` whose `column` is one of `ids`."""
    out: list[dict[str, Any]] = []
    for i in range(0, len(ids), IDS):
        some = ids[i:i + IDS]
        out += every_row(lambda: client.table(table).select(columns).in_(column, some))
    return out

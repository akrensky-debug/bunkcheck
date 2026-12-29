"""The suite's fixed "today" (tests/clock.py) holds, and behaves like the real clock otherwise."""

from __future__ import annotations

import ast
import re
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from pydantic import BaseModel

from campfinder.services import season
from tests import clock


def test_every_test_starts_on_the_same_day() -> None:
    assert date.today() == clock.TODAY == date(2026, 12, 15)
    assert abs(datetime.now(timezone.utc) - clock.FROZEN) < timedelta(minutes=5)


def test_the_app_sees_it_too() -> None:
    assert season.planning_year() == 2027


def test_time_still_moves() -> None:
    first, started = datetime.now(timezone.utc), time.monotonic()
    while time.monotonic() - started < 0.01:
        pass
    assert datetime.now(timezone.utc) > first


def test_a_test_can_pick_another_day() -> None:
    clock.set_today(date(2027, 7, 4))
    assert date.today() == date(2027, 7, 4)
    assert season.planning_year() == 2028


def test_set_today_does_not_leak_into_the_next_test() -> None:
    assert date.today() == clock.TODAY


def test_real_and_fixed_dates_are_the_same_kind_of_thing() -> None:
    real = clock.REAL_DATE(2026, 1, 2)
    assert isinstance(real, date)
    assert isinstance(date.today(), clock.REAL_DATE)
    assert isinstance(clock.REAL_DATETIME(2026, 1, 2), datetime)
    assert not isinstance(real, datetime)
    assert type(date.today()) is clock.REAL_DATE
    assert type(datetime.now()) is clock.REAL_DATETIME


def test_naive_now_is_local_time_like_the_real_one() -> None:
    local = datetime.now(timezone.utc).astimezone().replace(tzinfo=None)
    assert abs(local - datetime.now()) < timedelta(seconds=1)


def test_pydantic_takes_the_fixed_names_as_real_types() -> None:
    class Window(BaseModel):
        opens: date
        at: datetime | None = None

    window = Window(opens="2027-01-15", at="2027-01-15T09:00:00Z")
    assert type(window.opens) is clock.REAL_DATE
    assert Window.model_json_schema()["properties"]["opens"]["format"] == "date"


def test_no_module_captures_the_clock_when_it_loads() -> None:
    """`default_factory=date.today` keeps the real function, which a fixed clock can't reach.
    Call it inside a lambda or function instead, so it reads `date` when it runs."""
    captured = re.compile(r"\b(date\.today|datetime\.(now|utcnow|today))\b(?!\s*\()")
    root = Path(__file__).resolve().parent.parent / "campfinder"
    found = [
        f"{path.relative_to(root.parent)}:{n}"
        for path in root.rglob("*.py")
        for n, line in enumerate(path.read_text().splitlines(), 1)
        if captured.search(line.split("#")[0])
    ]
    assert found == []


def test_no_test_module_reads_the_clock_when_it_loads() -> None:
    """A test module's top-level code runs before the fixed clock is in place.
    Use clock.TODAY there, or move the call into the test."""
    reads = {"today", "now", "utcnow", "planning_year", "summer_year"}
    tests = Path(__file__).resolve().parent
    found = []
    for path in tests.rglob("*.py"):
        for stmt in ast.parse(path.read_text()).body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            for node in ast.walk(stmt):
                if not isinstance(node, ast.Call) or node.args or node.keywords:
                    continue
                name = getattr(node.func, "attr", None) or getattr(node.func, "id", None)
                if name in reads:
                    found.append(f"{path.relative_to(tests.parent)}:{node.lineno}")
    assert found == []

"""
One fixed "today" for the whole test suite.

The app plans around the calendar: `services.season.planning_year` rolls over on 1 July,
registration days pass, and alerts and reminders count days. Tests written in December 2026
assume the 2027 season is the one being planned, so run on the real clock they started failing
the day the calendar moved on (one test from March 2027, 18 from July 2027).

The `fixed_clock` fixture in conftest.py starts every test at FROZEN instead. Time still moves
from there, so timeouts, rate limits and "was this before that" checks behave as usual. Only
our own modules see it (campfinder.* and tests.*); libraries such as asyncpg and httpx keep the
real clock, and so does Postgres's own now(). Running the suite with the system date moved to
2027 and 2029 showed no test needs the two to agree.

No library: each of our modules imports `date` and `datetime` by name, so the fixture swaps
those names for the subclasses below. `isinstance` still works both ways, because the
metaclass checks against the real types.

To test a different day, call `clock.set_today(...)` in a test, or pass `today=` where a
function takes it.
"""

from __future__ import annotations

import datetime as _dt
import sys
import time as _time
from pathlib import Path
from typing import Any, Iterator

REAL_DATE = _dt.date
REAL_DATETIME = _dt.datetime

# Noon in Providence on a December weekday: the 2027 season is being planned and registration
# for most camps hasn't opened yet. Change it only with the tests that depend on it.
FROZEN = REAL_DATETIME(2026, 12, 15, 17, 0, tzinfo=_dt.timezone.utc)
TODAY = FROZEN.date()

_start = FROZEN
_started_at = _time.monotonic()


def set_today(when: _dt.date | _dt.datetime) -> None:
    """Restart the clock at `when` (a date means noon UTC that day). The fixture resets it."""
    global _start, _started_at
    if not isinstance(when, REAL_DATETIME):
        when = REAL_DATETIME(when.year, when.month, when.day, 12, tzinfo=_dt.timezone.utc)
    elif when.tzinfo is None:
        when = when.replace(tzinfo=_dt.timezone.utc)
    _start, _started_at = when, _time.monotonic()


def reset() -> None:
    set_today(FROZEN)


def _utc_now() -> _dt.datetime:
    return _start + _dt.timedelta(seconds=_time.monotonic() - _started_at)


class _DateMeta(type):
    def __instancecheck__(cls, obj: Any) -> bool:
        return isinstance(obj, REAL_DATE)

    def __subclasscheck__(cls, sub: type) -> bool:
        return issubclass(sub, REAL_DATE)


class _DatetimeMeta(_DateMeta):
    def __instancecheck__(cls, obj: Any) -> bool:
        return isinstance(obj, REAL_DATETIME)

    def __subclasscheck__(cls, sub: type) -> bool:
        return issubclass(sub, REAL_DATETIME)


class FixedDate(REAL_DATE, metaclass=_DateMeta):
    # Type hints in our modules resolve to this class; Pydantic and FastAPI should see a date.
    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: Any) -> Any:
        return handler(REAL_DATE)

    @classmethod
    def today(cls) -> _dt.date:  # type: ignore[override]
        return _utc_now().astimezone().date()  # local, like the real date.today()


class FixedDatetime(REAL_DATETIME, metaclass=_DatetimeMeta):
    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: Any) -> Any:
        return handler(REAL_DATETIME)

    @classmethod
    def now(cls, tz: _dt.tzinfo | None = None) -> _dt.datetime:  # type: ignore[override]
        now = _utc_now()
        return now.astimezone(tz) if tz is not None else now.astimezone().replace(tzinfo=None)

    @classmethod
    def utcnow(cls) -> _dt.datetime:  # type: ignore[override]
        return _utc_now().replace(tzinfo=None)

    @classmethod
    def today(cls) -> _dt.datetime:  # type: ignore[override]
        return cls.now()


_ROOT = Path(__file__).resolve().parent.parent
_OURS = (str(_ROOT / "campfinder"), str(_ROOT / "tests"))
_SKIP = {__name__}


def _our_modules() -> Iterator[Any]:
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None) or ""
        if name not in _SKIP and path.startswith(_OURS):
            yield module


def swaps() -> list[tuple[Any, str, Any]]:
    """Every (module, name, fixed class) to set: our modules' `date` and `datetime` names."""
    found = []
    for module in _our_modules():
        for name, value in vars(module).items():
            if value is REAL_DATE:
                found.append((module, name, FixedDate))
            elif value is REAL_DATETIME:
                found.append((module, name, FixedDatetime))
    return found

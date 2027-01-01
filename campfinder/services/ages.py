"""
Who a camp is for, from what the camp says: ages, or grades when that's all it gives.

123 live camps list grades and no ages (31 December 2026). Search used to read ages only, so those
camps matched every child and their cards said nothing about who they're for. Here a grade range
stands in for ages when filtering, with a year of slack each way, and the label repeats the camp's
own words ("Grades K to 5"), never an age we worked out.
"""

from __future__ import annotations

from typing import Any

# A child going into grade G is usually G + 5 in the summer, and one finishing it G + 6. Camps
# use either sense ("entering", "completed"), so a grade range covers the youngest child going
# into its lowest grade, a year younger still for a summer birthday, and the oldest finishing
# its highest grade, a year older still. Wrongly hiding a camp costs more than showing one.
YOUNGEST_FOR_GRADE = 4
OLDEST_FOR_GRADE = 7


def age_range(camp: dict[str, Any]) -> tuple[int | None, int | None]:
    """The ages to filter on: the camp's own, or, when it gives none, the ones its grades cover."""
    lo, hi = camp.get("age_min"), camp.get("age_max")
    if lo is not None or hi is not None:
        return lo, hi
    g_lo, g_hi = camp.get("grade_min"), camp.get("grade_max")
    return (None if g_lo is None else g_lo + YOUNGEST_FOR_GRADE,
            None if g_hi is None else g_hi + OLDEST_FOR_GRADE)


def fits_age(camp: dict[str, Any], age: int | None) -> bool:
    if age is None:
        return True
    lo, hi = age_range(camp)
    return (lo is None or age >= lo) and (hi is None or age <= hi)


def _grade(g: int) -> str:
    return "pre-K" if g < 0 else "K" if g == 0 else str(g)


def ages_label(camp: dict[str, Any]) -> str | None:
    """'Ages 5 to 12', 'Ages 8 and up', 'Grades K to 5', 'Grade 3'; None when the camp says neither."""
    lo, hi = camp.get("age_min"), camp.get("age_max")
    if lo is not None and hi is not None:
        return f"Age {lo}" if lo == hi else f"Ages {lo} to {hi}"
    if lo is not None:
        return f"Ages {lo} and up"
    if hi is not None:
        return f"Ages up to {hi}"
    g_lo, g_hi = camp.get("grade_min"), camp.get("grade_max")
    if g_lo is not None and g_hi is not None:
        return f"Grade {_grade(g_lo)}" if g_lo == g_hi else f"Grades {_grade(g_lo)} to {_grade(g_hi)}"
    if g_lo is not None:
        return f"Grades {_grade(g_lo)} and up"
    if g_hi is not None:
        return f"Grades up to {_grade(g_hi)}"
    return None

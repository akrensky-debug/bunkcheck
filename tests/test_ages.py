"""Grades stand in for ages when a camp gives only grades (campfinder/services/ages.py)."""
from __future__ import annotations

import pytest

from campfinder.services.ages import age_range, ages_label, fits_age


@pytest.mark.parametrize("camp,label", [
    ({"age_min": 5, "age_max": 12}, "Ages 5 to 12"),
    ({"age_min": 7, "age_max": 7}, "Age 7"),
    ({"age_min": 8}, "Ages 8 and up"),
    ({"age_max": 6}, "Ages up to 6"),
    ({"grade_min": 0, "grade_max": 5}, "Grades K to 5"),
    ({"grade_min": -1, "grade_max": 2}, "Grades pre-K to 2"),
    ({"grade_min": 3, "grade_max": 3}, "Grade 3"),
    ({"grade_min": 6}, "Grades 6 and up"),
    ({"age_min": 6, "age_max": 11, "grade_min": 1, "grade_max": 5}, "Ages 6 to 11"),   # ages win
    ({}, None),
])
def test_the_label_repeats_what_the_camp_says(camp: dict, label: str | None) -> None:
    assert ages_label(camp) == label


def test_grades_cover_entering_and_finishing_with_a_year_of_slack() -> None:
    grades_1_to_5 = {"grade_min": 1, "grade_max": 5}
    assert age_range(grades_1_to_5) == (5, 12)
    assert [a for a in range(3, 15) if fits_age(grades_1_to_5, a)] == list(range(5, 13))
    high_school = {"grade_min": 9, "grade_max": 12}
    assert not fits_age(high_school, 6) and fits_age(high_school, 14) and fits_age(high_school, 18)


def test_ages_beat_grades_and_nothing_known_fits_everyone() -> None:
    assert not fits_age({"age_min": 10, "age_max": 14, "grade_min": 0, "grade_max": 2}, 5)
    assert fits_age({}, 4) and fits_age({"grade_min": 3}, None)


async def test_search_by_age_reads_grades_and_the_card_says_them(db) -> None:
    from campfinder.agent import tools
    from campfinder.services.search import search_camps, to_search_result

    base = {"city": "Providence", "state": "RI", "zip": "02906", "is_active": True, "camp_type": "day", "is_day_camp": True}
    db.table("camps").insert([
        {**base, "id": "eeeeeeee-0000-0000-0000-000000000001", "name": "Little Ones", "grade_min": -1, "grade_max": 1},
        {**base, "id": "eeeeeeee-0000-0000-0000-000000000002", "name": "Teen Leaders", "grade_min": 9, "grade_max": 12},
        {**base, "id": "eeeeeeee-0000-0000-0000-000000000003", "name": "Says Nothing"},
    ]).execute()
    found = {r["name"] for r in await search_camps(db, location="Providence, RI", age=5)}
    assert found == {"Little Ones", "Says Nothing"}          # the teen program no longer shows for a 5-year-old
    teen = next(r for r in await search_camps(db, location="Providence, RI", age=15) if r["name"] == "Teen Leaders")
    assert to_search_result(teen).ages_label == "Grades 9 to 12"
    out = await tools.run_tool("search_camps", {"location": "Providence, RI", "age": 4})
    assert {c["name"]: c.get("ages_label") for c in out.content["camps"]} == {"Little Ones": "Grades pre-K to 1",
                                                                              "Says Nothing": None}

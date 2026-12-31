"""The search API takes only the sorts it can do. "cheapest" used to come back 200 and unsorted."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from campfinder.models.search import SearchRequest


@pytest.mark.parametrize("sort", ["best_match", "distance", "price"])
def test_known_sorts_are_taken(sort: str) -> None:
    assert SearchRequest(location="Providence, RI", sort=sort).sort == sort


def test_an_unknown_sort_is_refused() -> None:
    with pytest.raises(ValidationError):
        SearchRequest(location="Providence, RI", sort="cheapest")

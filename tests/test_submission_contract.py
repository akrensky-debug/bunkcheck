"""The site's "List your camp" form and POST /api/v1/submissions must agree on field names.

They didn't (issue #181): the form sent contact_email and description_short, the API required
email and read description, so every submission from the site failed with a 422. Pydantic drops
fields it doesn't know without a word, so this test reads the form's own request type in
frontend/lib/api.ts and checks every name against the API model.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from campfinder.models.operator import CampSubmissionCreate
from campfinder.routers import operators

API_TS = Path(__file__).resolve().parents[1] / "frontend" / "lib" / "api.ts"


def submit_camp_fields() -> dict[str, bool]:
    """The fields of submitCamp's `data` type, each mapped to whether it is required."""
    source = API_TS.read_text()
    match = re.search(r"export async function submitCamp\(data: \{(.*?)\n\}\)", source, re.S)
    assert match, "submitCamp's request type not found in frontend/lib/api.ts"
    fields = re.findall(r"^\s*(\w+)(\??):", match.group(1), re.M)
    assert fields, "no fields parsed from submitCamp's request type"
    return {name: optional != "?" for name, optional in fields}


@pytest.fixture(autouse=True)
def _fresh_limits() -> None:
    operators.submissions_per_ip.clear()


def test_every_field_the_form_sends_is_one_the_api_reads() -> None:
    unknown = set(submit_camp_fields()) - set(CampSubmissionCreate.model_fields)
    assert not unknown, f"the form sends fields the API drops: {sorted(unknown)}"


def test_every_field_the_api_requires_the_form_sends_every_time() -> None:
    sent_always = {name for name, required in submit_camp_fields().items() if required}
    required = {name for name, f in CampSubmissionCreate.model_fields.items() if f.is_required()}
    assert required <= sent_always, f"the API requires fields the form may leave out: {sorted(required - sent_always)}"


def test_what_the_form_sends_is_stored(client: TestClient, db: Any) -> None:
    # The body frontend/app/operators/submit/page.tsx builds from a filled-in form.
    body = {
        "name": "Sunrise Day Camp", "city": "Warwick", "state": "RI", "camp_type": "day",
        "email": "director@sunrise.example", "contact_name": "Pat Lee", "phone": "401-555-0100",
        "website_url": "https://sunrise.example", "description": "Ages 5 to 12, July and August.",
        "age_min": 5, "age_max": 12, "notes": "Price per week: $650",
        "primary_categories": ["sports", "nature"],
    }
    res = client.post("/api/v1/submissions", json=body, headers={"X-Real-IP": "203.0.113.9"})
    assert res.status_code == 200, res.text
    (row,) = db.table("camp_submissions").select("*").execute().data
    assert {k: row[k] for k in body} == body

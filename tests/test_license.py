"""A camp's state license: sourced, shown only while it runs, and checked against the state's register."""

from __future__ import annotations

from datetime import date

import pytest

from campfinder.ingest import ct_register
from campfinder.seed.import_real import build_rows, load_dataset, to_sql, validate
from campfinder.services.camps import current_license

LICENSE = {"state": "CT", "number": "YCYC.00055", "expires": "2027-06-30"}


def _record(**extra: object) -> dict:
    rec = {"slug": "licensed-camp", "name": "Licensed Camp", "website_url": "https://example.org/camp", "city": "Hamden",
           "state": "CT", "zip": "06514", "camp_type": "day", "season_year": 2027, **extra}
    rec["sources"] = [{"url": "https://example.org/camp", "checked": "2026-12-30",
                       "fields": [k for k in rec if k not in ("slug", "season_year")]}]
    return rec


def test_validator_wants_a_whole_license_from_the_camps_own_state() -> None:
    assert validate([("Connecticut", _record(license=LICENSE))]) == []
    for bad, says in (({"state": "CT", "number": "1"}, "must be an object"), ({**LICENSE, "expires": "June"}, "YYYY-MM-DD"),
                      ({**LICENSE, "state": "RI"}, "camp's state")):
        assert any(says in e for e in validate([("Connecticut", _record(license=bad))]))


def test_license_is_json_or_null_in_the_database() -> None:
    held = to_sql(*build_rows([("Connecticut", _record(license=LICENSE))]))[0]
    assert '"number": "YCYC.00055"' in held
    assert build_rows([("Connecticut", _record())])[0][0]["license"] is None


def test_an_expired_license_is_not_shown() -> None:
    assert current_license({"license": LICENSE}, date(2027, 6, 30)) == LICENSE
    assert current_license({"license": LICENSE}, date(2027, 7, 1)) is None
    assert current_license({}) is None


def test_register_check_names_what_changed() -> None:
    row = {"active": "1", "expirationdate": "2027-06-30T00:00:00.000", "status": "ACTIVE"}
    camp = [("Connecticut", _record(license=LICENSE))]
    assert ct_register.changes(camp, {"YCYC.00055": row}) == []
    assert "not in the register" in ct_register.changes(camp, {})[0]
    gone = {**row, "active": "0", "status": "INACTIVE", "statusreason": "REVOKED"}
    assert "REVOKED" in ct_register.changes(camp, {"YCYC.00055": gone})[0]
    renewed = {**row, "expirationdate": "2028-06-30T00:00:00.000"}
    assert "2028-06-30" in ct_register.changes(camp, {"YCYC.00055": renewed})[0]


def test_a_short_answer_is_not_read_as_licenses_withdrawn(monkeypatch) -> None:
    class Short:
        def raise_for_status(self) -> None: ...
        def json(self) -> list: return []
    monkeypatch.setattr(ct_register.httpx, "get", lambda *a, **k: Short())
    with pytest.raises(RuntimeError, match="only 0 rows"):
        ct_register.fetch()


def test_every_license_we_publish_cites_its_own_record() -> None:
    for _, c in load_dataset():
        if c.get("license"):
            src = next(s["url"] for s in c["sources"] if "license" in s["fields"])
            assert src == ct_register.source_url(c["license"]["number"])


def test_camp_detail_carries_the_license(db, client) -> None:
    db.table("camps").insert({"id": "aaaaaaaa-0000-0000-0000-000000000009", "name": "L", "city": "Hamden", "state": "CT", "zip": "06514",
                              "camp_type": "day", "verification_status": "unverified", "is_active": True,
                              "license": {**LICENSE, "expires": "2099-06-30"}}).execute()
    assert client.get("/api/v1/camps/aaaaaaaa-0000-0000-0000-000000000009").json()["license"]["number"] == "YCYC.00055"

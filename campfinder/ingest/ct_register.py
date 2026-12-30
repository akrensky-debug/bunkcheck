"""
Connecticut's public register of licensed youth camps, against our listings.

    python -m campfinder.ingest.ct_register            # licenses that changed, and how much of the state we cover
    python -m campfinder.ingest.ct_register --gap      # also list the licensed camps we haven't matched

The register (data.ct.gov/d/hprw-2usc, refreshed daily by the state) says which camps hold a license
and until when. A listing's `license` is matched by hand, by name and address: names alone mislead,
because many operators share a site. This changes nothing. It names each listing whose license is no
longer active or has a new date, so a person can update the record, and exits 1 when there is one.

A camp with no `license` is not unlicensed. Connecticut exempts some programs, and a match may be missing.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

import httpx

from campfinder.seed.import_real import load_dataset

REGISTER = "https://data.ct.gov/resource/hprw-2usc.json"


def source_url(number: str) -> str:
    """The state's own record for one license."""
    return f"{REGISTER}?fullcredentialcode={number}"


def fetch() -> dict[str, dict[str, Any]]:
    res = httpx.get(REGISTER, params={"$limit": 50000}, timeout=60)
    res.raise_for_status()
    rows = res.json()
    if len(rows) < 1000:  # it holds about 1,600; a short answer must not read as licenses withdrawn
        raise RuntimeError(f"The register answered with only {len(rows)} rows")
    return {r["fullcredentialcode"]: r for r in rows}


def changes(records: list[tuple[str, dict[str, Any]]], register: dict[str, dict[str, Any]]) -> list[str]:
    """One line for each listing whose license no longer matches the register."""
    out = []
    for _, camp in records:
        lic = camp.get("license")
        if not lic or lic["state"] != "CT":
            continue
        row = register.get(lic["number"])
        if row is None:
            out.append(f"{camp['slug']}: {lic['number']} is not in the register")
        elif row.get("active") != "1":
            out.append(f"{camp['slug']}: {lic['number']} is now {row.get('status')} ({row.get('statusreason')})")
        elif row["expirationdate"][:10] != lic["expires"]:
            out.append(f"{camp['slug']}: {lic['number']} now runs to {row['expirationdate'][:10]}, we say {lic['expires']}")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m campfinder.ingest.ct_register", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gap", action="store_true", help="list active licensed camps no listing is matched to")
    args = p.parse_args(argv)
    register, records = fetch(), load_dataset()
    active = {n: r for n, r in register.items() if r.get("active") == "1"}
    held = {c["license"]["number"] for _, c in records if (c.get("license") or {}).get("state") == "CT"}
    listed = sum(1 for _, c in records if c.get("state") == "CT")
    print(f"{len(active)} active licenses, {len(held & set(active))} matched to our {listed} Connecticut listings")
    if args.gap:
        for n, r in sorted(active.items(), key=lambda x: (x[1].get("city") or "", x[1]["name"])):
            if n not in held:
                print(f"  {n} {r['name']}, {(r.get('city') or '').title()}")
    changed = changes(records, register)
    for line in changed:
        print("CHANGED", line)
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())

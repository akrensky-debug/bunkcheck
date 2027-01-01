"""
Where each camp is: its street address, placed on the map by the US Census Bureau's geocoder.

    python -m campfinder.seed.geocode            # look up addresses that are new or changed
    python -m campfinder.seed.geocode --all      # look up every address again

Free, no key, up to 10,000 addresses at once. Results go in data/geocodes.json, which
seed/import_real.py reads. A result counts only when the geocoder found one place and its ZIP is the
camp's own: with a wrong ZIP it has usually picked a street of the same name in another town. A camp
with no result is placed at its town's center, and the site says so.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
from datetime import date
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "data" / "geocodes.json"
URL = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"


def address_key(camp: dict[str, Any]) -> str:
    """The address a result belongs to. When a camp's address changes, its old place stops counting."""
    return ", ".join(str(camp.get(k) or "").strip() for k in ("street_address", "city", "state", "zip"))


def load(path: Path = FILE) -> dict[str, dict[str, Any]]:
    return json.loads(path.read_text()) if path.exists() else {}


def place(camp: dict[str, Any], places: dict[str, dict[str, Any]]) -> tuple[float, float] | tuple[None, None]:
    """(lat, lng) for the address the camp has now, or (None, None)."""
    found = places.get(camp["slug"])
    if not found or found["address"] != address_key(camp) or found.get("lat") is None:
        return None, None
    return found["lat"], found["lng"]


def parse(text: str, camps: dict[str, dict[str, Any]], checked: str) -> dict[str, dict[str, Any]]:
    """The geocoder's CSV, as {slug: {address, checked, and lat, lng, matched when it counts}}."""
    out: dict[str, dict[str, Any]] = {}
    for row in csv.reader(io.StringIO(text)):
        camp = camps.get(row[0])
        if not camp:
            continue
        entry: dict[str, Any] = {"address": address_key(camp), "checked": checked}
        if len(row) > 5 and row[2] == "Match":
            street_city, state, zip_code = row[4].rsplit(", ", 2)
            if zip_code == camp["zip"] and state == camp["state"]:
                lng, lat = (round(float(v), 5) for v in row[5].split(","))
                entry.update(lat=lat, lng=lng, matched=row[4])
        out[camp["slug"]] = entry
    return out


def look_up(camps: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    rows = io.StringIO()
    csv.writer(rows).writerows([c["slug"], c["street_address"], c["city"], c["state"], c["zip"]] for c in camps)
    res = httpx.post(URL, data={"benchmark": "Public_AR_Current"}, files={"addressFile": ("a.csv", rows.getvalue())}, timeout=300)
    res.raise_for_status()
    return parse(res.text, {c["slug"]: c for c in camps}, date.today().isoformat())


def main() -> None:
    from campfinder.seed.import_real import load_dataset
    p = argparse.ArgumentParser(description="Place camps on the map from their street addresses.")
    p.add_argument("--all", action="store_true", help="Look up every address, not only new or changed ones.")
    args = p.parse_args()
    camps = [c for _, c in load_dataset() if c.get("street_address")]
    kept = {} if args.all else {c["slug"]: load()[c["slug"]] for c in camps
                                if load().get(c["slug"], {}).get("address") == address_key(c)}
    todo = [c for c in camps if c["slug"] not in kept]
    found = {**kept, **(look_up(todo) if todo else {})}
    FILE.write_text(json.dumps(dict(sorted(found.items())), indent=1, ensure_ascii=False) + "\n")
    print(f"{len(todo)} looked up; {sum('lat' in v for v in found.values())} of {len(camps)} addresses placed")


if __name__ == "__main__":
    main()

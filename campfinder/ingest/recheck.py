"""
Which published listings may be out of date: read each listing's price page and flag changes.

    python -m campfinder.ingest.recheck [--out recheck.json] [--limit N]

For every camp, the pages its sessions and prices are sourced to are fetched with the repo's
honest fetcher (a refusal is final and is reported, never worked around). Two flags:

- `now_next`: the listing is for last season and the page now mentions the season parents are
  planning (often only an announcement; a person or the first pass decides).
- `price_missing`: a price we recorded no longer appears anywhere on the page.

It changes nothing. Flagged camps get a refresh draft in data/drafts/refresh/<file>/<slug>.json,
which `python -m campfinder.ingest.promote --replace` puts in place once a person has checked it.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path
from typing import Any

from campfinder.ingest.fetch import Refused, fetch
from campfinder.seed.import_real import DATA_DIR
from campfinder.services.season import planning_year

PRICE_FIELDS = {"sessions", "price_min", "price_max", "price_per_week"}


def jobs(data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    out = []
    for f in sorted(data_dir.glob("*.json")):
        for c in json.loads(f.read_text())["camps"]:
            prices = sorted({round(float(x)) for x in
                             [c.get("price_min"), c.get("price_max"), c.get("price_per_week")]
                             + [s.get("price") for s in c.get("sessions") or []] if x})
            for s in c.get("sources") or []:
                if PRICE_FIELDS & set(s["fields"]):
                    out.append({"file": f.stem, "slug": c["slug"], "season": c["season_year"],
                                "url": s["url"], "prices": prices})
    return out


def amounts(text: str) -> set[int]:
    """Every whole-dollar figure on the page, however it is printed: $1,800 / 1800.00 / "$" "375" ".00"."""
    found = set()
    for m in re.findall(r"(?<![\d.])(\d{1,3}(?:,\d{3})+|\d+)(?:\.\d\d)?(?!\d)", text):
        found.add(int(m.replace(",", "")))
    return found


def flags_for(job: dict[str, Any], text: str, year: int) -> dict[str, Any]:
    flags = []
    if job["season"] < year and str(year) in text:
        flags.append("now_next")
    seen = amounts(text)
    missing = [p for p in job["prices"] if p not in seen]
    if missing:
        flags.append("price_missing")
    return {"flags": flags, "missing": missing}


async def _one(job: dict[str, Any], sem: asyncio.Semaphore, year: int) -> dict[str, Any]:
    async with sem:
        try:
            page = await asyncio.wait_for(fetch(job["url"]), 120)
            return {**job, "status": "ok", **flags_for(job, page.text, year)}
        except Refused as e:
            return {**job, "status": "refused", "flags": ["refused"], "error": str(e)[:200]}
        except Exception as e:  # a page that fails is reported, not retried another way
            return {**job, "status": "failed", "flags": ["failed"], "error": f"{type(e).__name__}: {e}"[:200]}


async def run(limit: int | None = None, concurrency: int = 6) -> list[dict[str, Any]]:
    sem, year = asyncio.Semaphore(concurrency), planning_year()
    return await asyncio.gather(*(_one(j, sem, year) for j in jobs()[:limit]))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m campfinder.ingest.recheck", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=Path("recheck.json"))
    p.add_argument("--limit", type=int)
    args = p.parse_args(argv)
    results = asyncio.run(run(args.limit))
    args.out.write_text(json.dumps(results, indent=1))
    counts: dict[str, int] = {}
    for r in results:
        for f in r["flags"] or ["clean"]:
            counts[f] = counts.get(f, 0) + 1
    print(f"{len(results)} pages: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())

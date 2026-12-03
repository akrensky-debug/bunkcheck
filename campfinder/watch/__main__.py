"""
Run the re-read by hand:

    python -m campfinder.watch [--limit 40] [--dry-run] [--at ISO-TIME]

It reads the next camps not read today, whatever the day (the hourly tick runs it only on Monday
and Tuesday mornings). --dry-run fetches and reads but records and emails nothing.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime

from campfinder.watch import service


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m campfinder.watch", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--limit", type=int, default=service.PER_TICK)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--at", type=datetime.fromisoformat)
    args = p.parse_args(argv)
    out = asyncio.run(service.run(args.at, args.dry_run, limit=args.limit, force=True))
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

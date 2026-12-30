"""Fetch one page with the repo's honest fetcher. Usage: python scripts/drafting/fetchpage.py URL"""
import asyncio, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[2]))
from campfinder.ingest.fetch import fetch, Refused
try:
    s = asyncio.run(fetch(sys.argv[1]))
except Refused as e:
    print("REFUSED (final):", e); sys.exit(2)
except Exception as e:
    print("FAILED:", type(e).__name__, e); sys.exit(1)
print(s.text[:80000])

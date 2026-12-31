"""For each refresh draft: fetch the pages its prices are sourced to and list draft prices no longer printed there."""
import asyncio, json, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[2]))
from campfinder.ingest.fetch import fetch, Refused
from campfinder.ingest.recheck import amounts
PF = {"sessions", "price_min", "price_max", "price_per_week", "fees"}
async def one(path, sem):
    d = json.load(open(path))
    prices = {round(float(x)) for x in [d.get("price_min"), d.get("price_max"), d.get("price_per_week")]
              + [s.get("price") for s in d.get("sessions") or []] if x}
    seen, notes = set(), []
    urls = [s["url"] for s in d["sources"] if PF & set(s["fields"])] + [f["source_url"] for f in d.get("fees") or [] if f.get("source_url")]
    async with sem:
        for u in dict.fromkeys(urls):
            try:
                seen |= amounts((await asyncio.wait_for(fetch(u), 120)).text)
            except Refused: notes.append("refused " + u)
            except Exception as e: notes.append(f"failed {u} {type(e).__name__}")
    return d["slug"], d["review"]["status"], sorted(prices - seen), notes
async def main():
    sem = asyncio.Semaphore(5)
    for slug, st, miss, notes in await asyncio.gather(*(one(p, sem) for p in sys.argv[1:])):
        print(("OK  " if not miss and not notes else "LOOK"), st[:5], slug, "missing:", miss, *notes)
asyncio.run(main())

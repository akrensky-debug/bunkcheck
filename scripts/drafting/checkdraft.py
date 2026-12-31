"""Validate new drafts exactly as promote would. Usage: python scripts/drafting/checkdraft.py data/drafts/<metro>/<slug>.json ..."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[2]))
from campfinder.seed.import_real import load_dataset, validate
others = list(load_dataset()); bad = 0
for p in map(Path, sys.argv[1:]):
    rec = {k: v for k, v in json.loads(p.read_text()).items() if k != "review"}
    errs = [e for e in validate(others + [(p.parent.name, rec)])]
    print("OK  " if not errs else "FAIL", p.name, *["\n   " + e for e in errs]); bad += bool(errs)
sys.exit(1 if bad else 0)

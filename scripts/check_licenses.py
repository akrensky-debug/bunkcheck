"""Fail the build when a dependency we ship has a license we haven't agreed to.

    python scripts/check_licenses.py --python            the packages installed in this environment
    python scripts/check_licenses.py --npm frontend      every package in frontend/package-lock.json
    add --markdown to print the table for docs/legal/licenses.md

Python packages are read from their installed metadata (License-Expression, then License, then
the classifiers). npm packages are read from each installed package.json, because the
lockfile records few licenses. Run it after `pip install -r requirements.txt` or `npm ci`.

A package passes when its license is on ALLOWED (for "A OR B", one side is enough; for
"A AND B", both must be) or it is named in EXCEPTIONS with the license it had when we agreed.
Everything else fails: copyleft (GPL, AGPL, LGPL, MPL, SSPL, EUPL), unknown or missing. A
changed license on an excepted package fails too, so it gets looked at again.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ALLOWED = {
    "MIT", "MIT-0", "ISC", "0BSD", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0", "PSF-2.0",
    "Python-2.0", "BlueOak-1.0.0", "Unlicense", "CC0-1.0", "Zlib",
}

# name: (license as found, why we accept it). Decided 1 December 2026, docs/legal/licenses.md.
EXCEPTIONS = {
    "certifi": ("MPL-2.0", "Mozilla's CA bundle, used unmodified. MPL obligations apply only to "
                           "files we change and distribute; we change none and distribute none"),
    "caniuse-lite": ("CC-BY-4.0", "Browser-support data used by the build. Attribution is in "
                                  "docs/legal/licenses.md"),
    # Added 29 December 2026: Next.js 15.5 brought these in.
    **{name: (lic, "sharp and libvips, an optional extra of Next.js, installed unmodified. No page uses "
                   "next/image, it runs only on the server, and nothing of it is sent to visitors")
       for name, lic in {
           "@img/sharp-libvips-linux-x64": "LGPL-3.0-or-later",
           "@img/sharp-libvips-linuxmusl-x64": "LGPL-3.0-or-later",
           "@img/sharp-wasm32": "Apache-2.0 AND LGPL-3.0-or-later AND MIT",
       }.items()},
}

# Free-text names packages use, mapped to SPDX ids.
ALIASES = {
    "mit license": "MIT", "the mit license (mit)": "MIT", "mit": "MIT",
    "apache 2": "Apache-2.0", "apache 2.0": "Apache-2.0", "apache license 2.0": "Apache-2.0",
    "apache software license": "Apache-2.0", "apache-2.0": "Apache-2.0",
    "bsd license": "BSD-3-Clause", "bsd": "BSD-3-Clause",
    "mozilla public license 2.0 (mpl 2.0)": "MPL-2.0",
    "python software foundation license": "PSF-2.0",
}


@dataclass
class Package:
    ecosystem: str
    name: str
    version: str
    license: str     # as found, normalized to SPDX where we could
    scope: str = ""  # npm: prod or dev


def normalize(raw: str | None) -> str:
    raw = (raw or "").strip()
    if not raw:
        return ""
    return ALIASES.get(raw.lower(), raw)


def verdict(pkg: Package) -> str | None:
    """None when the package passes; otherwise why it fails."""
    if pkg.name in EXCEPTIONS:
        agreed = EXCEPTIONS[pkg.name][0]
        return None if pkg.license == agreed else f"license changed from the agreed {agreed} to {pkg.license or 'none'}"
    if not pkg.license:
        return "no license found"
    expr = pkg.license.strip("()")
    if " OR " in expr:
        ok = any(normalize(p.strip("() ")) in ALLOWED for p in expr.split(" OR "))
    else:
        ok = all(normalize(p.strip("() ")) in ALLOWED for p in expr.split(" AND "))
    if ok:
        return None
    if re.search(r"\b(A?GPL|LGPL|MPL|SSPL|EUPL|OSL|CDDL|EPL)", expr, re.I):
        return f"copyleft: {expr}"
    return f"not on the allowed list: {expr}"


def python_packages() -> list[Package]:
    from importlib.metadata import distributions

    out = []
    for d in distributions():
        m = d.metadata
        lic = m.get("License-Expression") or ""
        if not lic:
            text = (m.get("License") or "").strip()
            first = text.splitlines()[0] if text else ""
            # A whole license pasted into the field is no answer; fall back to the classifiers.
            lic = first if 0 < len(first) <= 60 and len(text.splitlines()) == 1 else ""
        if not lic:
            classes = [normalize(c.split("::")[-1].strip()) for c in m.get_all("Classifier") or []
                       if c.startswith("License ::") and "OSI Approved" != c.split("::")[-1].strip()]
            lic = " OR ".join(sorted(set(classes)))
        out.append(Package("python", m["Name"], d.version, normalize(lic)))
    return sorted(out, key=lambda p: p.name.lower())


def npm_packages(root: Path) -> tuple[list[Package], list[str]]:
    lock = json.loads((root / "package-lock.json").read_text())
    out, absent = [], []
    for path, entry in lock["packages"].items():
        if not path:
            continue
        manifest = root / path / "package.json"
        name = path.split("node_modules/")[-1]
        if not manifest.exists():
            if entry.get("optional"):
                absent.append(name)  # a platform build this machine doesn't install
                continue
            raise SystemExit(f"{name} is in the lockfile but not installed: run npm ci first")
        data = json.loads(manifest.read_text())
        lic = data.get("license") or data.get("licenses") or ""
        if isinstance(lic, dict):
            lic = lic.get("type", "")
        if isinstance(lic, list):
            lic = " OR ".join(x.get("type", "") if isinstance(x, dict) else str(x) for x in lic)
        out.append(Package("npm", name, data.get("version", ""), normalize(lic), "dev" if entry.get("dev") else "prod"))
    return sorted(out, key=lambda p: (p.scope, p.name)), absent


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--python", action="store_true")
    ap.add_argument("--npm", metavar="DIR")
    ap.add_argument("--markdown", action="store_true")
    args = ap.parse_args(argv)
    pkgs: list[Package] = []
    absent: list[str] = []
    if args.python:
        pkgs += python_packages()
    if args.npm:
        found, absent = npm_packages(Path(args.npm))
        pkgs += found
    if not pkgs:
        ap.error("nothing to check: pass --python and/or --npm DIR")

    failures = [(p, why) for p in pkgs if (why := verdict(p))]
    if args.markdown:
        print("| Package | Version | Where | License | Status |\n| --- | --- | --- | --- | --- |")
        for p in pkgs:
            why = verdict(p)
            status = f"**Fails:** {why}" if why else ("Exception" if p.name in EXCEPTIONS else "OK")
            print(f"| {p.name} | {p.version} | {p.ecosystem}{' ' + p.scope if p.scope else ''} | {p.license or 'none'} | {status} |")
    counts: dict[str, int] = {}
    for p in pkgs:
        counts[p.license or "none"] = counts.get(p.license or "none", 0) + 1
    summary = ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
    print(f"{len(pkgs)} packages checked: {summary}", file=sys.stderr)
    if absent:
        print(f"not installed on this platform (optional builds): {', '.join(absent)}", file=sys.stderr)
    for p, why in failures:
        print(f"FAIL {p.ecosystem} {p.name} {p.version}: {why}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

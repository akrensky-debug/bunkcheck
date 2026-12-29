"""The license gate in CI (scripts/check_licenses.py) fails on what it should."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location("check_licenses", Path(__file__).parent.parent / "scripts/check_licenses.py")
cl = importlib.util.module_from_spec(_spec)
sys.modules["check_licenses"] = cl
_spec.loader.exec_module(cl)


def v(name: str, lic: str) -> str | None:
    return cl.verdict(cl.Package("npm", name, "1.0.0", cl.normalize(lic)))


@pytest.mark.parametrize("lic", ["MIT", "Apache-2.0", "ISC", "BSD-3-Clause", "MIT OR GPL-3.0-only",
                                 "Apache-2.0 OR BSD-3-Clause", "MIT AND PSF-2.0", "The MIT License (MIT)", "Apache 2"])
def test_permissive_passes(lic):
    assert v("pkg", lic) is None


@pytest.mark.parametrize("lic", ["GPL-3.0-only", "AGPL-3.0-or-later", "LGPL-2.1", "MPL-2.0", "SSPL-1.0",
                                 "MIT AND GPL-2.0-only", "EUPL-1.2"])
def test_copyleft_fails(lic):
    assert v("pkg", lic).startswith("copyleft")


@pytest.mark.parametrize("lic", ["", "UNLICENSED", "SEE LICENSE IN LICENSE.md", "CC-BY-NC-4.0"])
def test_missing_or_unknown_fails(lic):
    assert v("pkg", lic) is not None


def test_an_exception_holds_only_for_the_license_we_agreed_to():
    assert v("certifi", "MPL-2.0") is None
    assert "changed" in v("certifi", "GPL-3.0-only")
    assert v("caniuse-lite", "CC-BY-4.0") is None
    assert v("@img/sharp-libvips-linux-x64", "LGPL-3.0-or-later") is None
    assert "changed" in v("@img/sharp-libvips-linux-x64", "GPL-3.0-only")


def test_npm_reads_installed_manifests_and_skips_absent_platform_builds(tmp_path):
    (tmp_path / "package-lock.json").write_text(
        '{"packages": {"": {}, "node_modules/a": {}, "node_modules/b": {"dev": true},'
        ' "node_modules/c": {"optional": true}}}')
    for name, lic in (("a", '"GPL-3.0"'), ("b", '{"type": "MIT"}')):
        (tmp_path / "node_modules" / name).mkdir(parents=True)
        (tmp_path / "node_modules" / name / "package.json").write_text(f'{{"version": "1.0.0", "license": {lic}}}')
    pkgs, absent = cl.npm_packages(tmp_path)
    assert [(p.name, p.license, p.scope) for p in pkgs] == [("b", "MIT", "dev"), ("a", "GPL-3.0", "prod")]
    assert absent == ["c"]
    assert cl.main(["--npm", str(tmp_path)]) == 1

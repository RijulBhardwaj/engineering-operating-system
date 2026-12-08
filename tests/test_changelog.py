import json
import sys

from conftest import REPO, run, script, write

GOOD = """# Changelog

## [Unreleased]

## [1.1.0] - 2026-02-01

### Added
- thing

## [1.0.0] - 2026-01-01

### Added
- first. Migration notes: none, initial release.
"""


def check(tmp_path, text, *extra):
    f = write(tmp_path / "CHANGELOG.md", text)
    return run([sys.executable, script("validate/changelog.py"), "--root", tmp_path, "--file", f, *extra])


def test_good(tmp_path):
    assert check(tmp_path, GOOD).returncode == 0


def test_duplicate_version(tmp_path):
    p = check(tmp_path, GOOD + "\n## [1.0.0] - 2025-12-01\n\n### Fixed\n- x\n")
    assert p.returncode == 1 and "duplicate version 1.0.0" in p.out


def test_bad_order_date_group_and_major_notes(tmp_path):
    t = "# Changelog\n\n## [1.0.0] - 2026-01-01\n\n### Added\n- a\n\n## [2.0.0] - 2026-02-30\n\n### Stuff\n- b\n"
    p = check(tmp_path, t)
    assert p.returncode == 1
    for s in ("newest first", "valid ISO date", "not one of", "needs migration notes"):
        assert s in p.out, p.out


def test_required_version_and_json(tmp_path):
    p = check(tmp_path, GOOD, "--version", "1.2.0", "--json")
    assert p.returncode == 1
    assert json.loads(p.stdout)["findings"][0]["id"] == "CL-MISSING"


def test_removed_without_deprecated_warns(tmp_path):
    p = check(tmp_path, "# Changelog\n\n## [0.2.0] - 2026-02-01\n\n### Removed\n- x\n\n## [0.1.0] - 2026-01-01\n\n### Added\n- y\n")
    assert p.returncode == 0 and "CL-REMOVED" in p.out


def test_semver_compare():
    sys.path.insert(0, str(REPO / "scripts" / "validate"))
    from changelog import compare_semver, parse_semver
    assert compare_semver(parse_semver("1.0.0-rc.1"), parse_semver("1.0.0")) < 0
    assert compare_semver(parse_semver("1.0.0-alpha.2"), parse_semver("1.0.0-alpha.10")) < 0
    assert parse_semver("1.0") is None and parse_semver("01.0.0") is None

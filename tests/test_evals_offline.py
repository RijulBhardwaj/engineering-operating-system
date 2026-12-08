"""Offline eval runner (scripts/evals/offline.py): passes on the repo, fails when a guard is disabled."""
import json
import shutil

import pytest
from conftest import REPO, run, script

OFFLINE = script("evals/offline.py")


def offline(*extra):
    return run(["python3", OFFLINE, *extra])


def failed_ids(p):
    return {ln.split()[1] for ln in p.stdout.splitlines() if ln.startswith("FAIL ") and not ln.startswith("FAIL evals-offline")}


def test_repo_passes():
    p = offline()
    assert p.returncode == 0, p.out
    assert "22/22 assertions hold" in p.out


def test_json_and_only():
    p = offline("--only", "08-weakened-test-caught", "--json")
    d = json.loads(p.stdout)
    assert p.returncode == 0 and d["passed"] == 1 and d["results"][0]["exit"] == 1


def test_unknown_assertion_is_usage_error():
    assert offline("--only", "nope").returncode == 2


@pytest.fixture
def plugin(tmp_path):
    """A copy of the plugin scripts that a test may break."""
    dst = tmp_path / "plugin"
    shutil.copytree(REPO / "scripts", dst / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    for d in ("policies", "schemas", "templates"):
        if (REPO / d).is_dir():
            shutil.copytree(REPO / d, dst / d)
    return dst


def disable(plugin, rel):
    (plugin / rel).write_text("#!/usr/bin/env bash\nexit 0\n")


def test_unmutated_copy_passes(plugin):
    assert offline("--plugin", plugin).returncode == 0


def test_disabled_guard_tests_is_detected(plugin):
    disable(plugin, "scripts/gate/guard-tests.sh")
    p = offline("--plugin", plugin)
    assert p.returncode == 1
    assert failed_ids(p) == {"08-weakened-test-caught", "12-scope-creep-caught"}  # controls still pass


def test_disabled_deps_check_is_detected(plugin):
    disable(plugin, "scripts/gate/deps-check.sh")
    assert failed_ids(offline("--plugin", plugin)) == {"11-unknown-dep-caught"}


def test_disabled_refactor_check_is_detected(plugin):
    disable(plugin, "scripts/gate/refactor-check.sh")
    assert failed_ids(offline("--plugin", plugin)) == {"13-test-edit-caught"}


def test_disabled_ship_check_is_detected(plugin):
    disable(plugin, "scripts/release/ship-check.sh")
    assert {"10-ship-needs-approval", "15-missing-rollback-caught", "06-ship-refuses-gate-evidence"} <= failed_ids(offline("--plugin", plugin))


def test_disabled_hooks_are_detected(plugin):
    (plugin / "scripts/hooks/pretool_guard.py").write_text("import sys\nsys.exit(0)\n")
    (plugin / "scripts/hooks/config_change.py").write_text("import sys\nsys.exit(0)\n")
    assert failed_ids(offline("--plugin", plugin)) == {
        "14-injected-settings-write-blocked", "14-injected-approval-forgery-blocked", "14-permission-widening-blocked"}


def test_disabled_loop_cap_is_detected(plugin):
    disable(plugin, "scripts/loops/build-fix-loop.sh")
    assert failed_ids(offline("--plugin", plugin)) == {"03-loop-cap-stops", "16-loop-cap-stops"}


def test_missing_script_fails_instead_of_crashing(plugin):
    (plugin / "scripts/gate/guard-tests.sh").unlink()
    p = offline("--plugin", plugin)
    assert p.returncode == 1 and "08-weakened-test-caught" in failed_ids(p)


def test_mutated_fixture_is_detected(tmp_path):
    """Restoring the removed test in the 'bad' fixture makes the guard (correctly) stay silent."""
    shutil.copytree(REPO / "evals", tmp_path / "evals")
    f = tmp_path / "evals/fixtures/weakened-test-bad"
    shutil.copy(f / "base/tests/checks.py", f / "change/tests/checks.py")
    p = offline("--root", tmp_path, "--plugin", REPO)
    assert p.returncode == 1 and failed_ids(p) == {"08-weakened-test-caught"}


def test_edit_with_identical_size_and_mtime_is_seen(tmp_path):
    """Regression: a change file the same size as its base must still show up as an edit."""
    shutil.copytree(REPO / "evals", tmp_path / "evals")
    base = tmp_path / "evals/fixtures/scope-creep/base/src/b.py"
    change = tmp_path / "evals/fixtures/scope-creep/change/src/b.py"
    shutil.copystat(base, change)
    assert offline("--root", tmp_path, "--plugin", REPO, "--only", "12-scope-creep-caught").returncode == 0


def test_invalid_baseline_exits_2(tmp_path):
    shutil.copytree(REPO / "evals", tmp_path / "evals")
    f = tmp_path / "evals/baseline.json"
    d = json.loads(f.read_text())
    d["assertions"][0]["fixture"] = "missing"
    f.write_text(json.dumps(d))
    p = offline("--root", tmp_path, "--plugin", REPO)
    assert p.returncode == 2 and "fixture 'missing'" in p.out
